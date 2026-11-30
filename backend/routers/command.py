import logging
import anyio
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from dependencies.auth import require_session_token
from dependencies.database import get_database_session
from db.repositories.command import save_command_result
from engine import intent_recognition, system_status_executor
from schemas.command import (
    CommandRequest,
    CommandResponse,
    SystemStatusPayload,
)
from events import broadcaster


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/command",
    tags=["command"],
    dependencies=[Depends(require_session_token)],
)


@router.post("")
def command_post(
    request: CommandRequest,
    session: Session = Depends(get_database_session),
) -> CommandResponse:
    command_id = str(uuid.uuid4())
    intent = intent_recognition.intent_recogniser(request.prompt)
    error_code = None

    if intent == "SYSTEM_STATUS":
        try:
            payload = SystemStatusPayload.model_validate(
                system_status_executor.system_status_executor()
            )
        except Exception:
            # Keep the exception boundary around execution only.
            logger.error(
                "System-status execution failed for command %s",
                command_id,
            )

            error_code = "SYSTEM_STATUS_FAILED"

            response = CommandResponse(
                command_id=command_id,
                status="failed",
                intent="SYSTEM_STATUS",
                reply="Could not retrieve system status. Try again.",
                card_type="TEXT_REPLY",
                payload={},
            )
        else:
            response = CommandResponse(
                command_id=command_id,
                status="success",
                intent="SYSTEM_STATUS",
                reply="Showing system status",
                card_type="SYSTEM_STATUS",
                payload=payload,
            )
    else:
        response = CommandResponse(
            command_id=command_id,
            status="unsupported",
            intent="UNKNOWN",
            reply="Prompt is unsupported. Try 'show system status'.",
            card_type="TEXT_REPLY",
            payload={},
        )

    try:
        log_id = save_command_result(
            session,
            surface=request.surface,
            response=response,
            error_code=error_code,
        )
    except SQLAlchemyError:
        logger.error(
            "Could not persist command %s",
            command_id,
        )

        raise HTTPException(
            status_code=503,
            detail={
                "code": "ACTIVITY_SAVE_FAILED",
                "message": (
                    "The command finished, but saving its result "
                    "and activity record failed."
                ),
                "command_id": command_id,
                "command_result": response.model_dump(mode="json"),
            },
        ) from None
        
    anyio.from_thread.run_sync(
        broadcaster.publish,
        "COMMAND_UPDATED",
        {
            "command_id": response.command_id,
            "status": response.status,
        },
    )
        
    if error_code is not None:
        raise HTTPException(
            status_code=500,
            detail={
                "code": error_code,
                "message": response.reply,
                "command_id": command_id,
            },
        )

    return response