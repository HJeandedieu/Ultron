import time

from fastapi import Depends, APIRouter

from dependencies.auth import require_session_token
from schemas.health import Health

router = APIRouter(
    prefix="/health",
    tags=["health"],
    dependencies=[Depends(require_session_token)]
)

STARTED_AT = time.monotonic()

@router.get("")
def health_api() -> Health:
    return {
        "status": "ok",
        "version": "0.1.0",
        "api_version": "v1",
        "uptime_sec": int(time.monotonic() - STARTED_AT),
        "ai_mode": "offline",
        "capabilities": ["commands"],
        "subsystems":{}
    }