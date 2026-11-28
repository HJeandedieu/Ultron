from fastapi import APIRouter, Depends

from dependencies.auth import require_session_token
from schemas.command import CommandRequest, CommandResponse
from engine import intent_recognition, system_status_executor

router = APIRouter(
    prefix="/command",
    tags=["command"],
    dependencies=[Depends(require_session_token)]
)

@router.post("")
def command_post(request: CommandRequest) -> CommandResponse:
    prompt = request.prompt
    intent = intent_recognition.intent_recogniser(prompt)
    
    if intent == "SYSTEM_STATUS":
        system_status_payload = system_status_executor.system_status_executor()
        return {
            "command_id": "1",
            "status": "success",
            "intent": "SYSTEM_STATUS",
            "reply": "Showing system status",
            "card_type":"SYSTEM_STATUS",
            "payload": system_status_payload
        }
    else:
        return {
            "command_id": "1",
            "status": "unsupported",
            "intent": "UNKNOWN",
            "reply": "Prompt is unsupported, Try 'show system status'",
            "card_type": "TEXT_REPLY",
            "payload": {}
        }