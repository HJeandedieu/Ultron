from datetime import datetime, timezone

from sqlalchemy.orm import Session

from db.models.command import Command
from db.models.activity_log import ActivityLog
from schemas.command import CommandResponse


def save_command_result(
    session: Session,
    *,
    surface: str,
    response: CommandResponse,
    error_code: str | None = None,
) -> int:
    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
        
    )
    
    if response.status == "success":
        activity_status = "success"
        summary = "System status retrieved."
    elif response.status == "unsupported":
        activity_status = "skipped"
        summary = "Unsupported command."
    elif response.status == "failed":
        activity_status = "failed"
        summary = "System status retrieval failed."
    else:
        raise ValueError("This repository currently supports final command results only.")
    
    
    with session.begin():
        command = Command(
            id=response.command_id,
            surface=surface,
            intent=response.intent,
            status=response.status,
            result_json=response.model_dump_json(),
            created_at=timestamp,
            updated_at=timestamp
        )
        
        session.add(command)
        session.flush()
        
        activity = ActivityLog(
            command_id=response.command_id,
            action_type=response.intent,
            summary=summary,
            status=activity_status,
            error_code=error_code,
            created_at=timestamp,
        )
        
        session.add(activity)
        session.flush()
        log_id = activity.id

    return log_id