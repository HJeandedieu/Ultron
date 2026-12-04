import asyncio

from fastapi import Depends, APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from dependencies.database import get_database_session
from dependencies.auth import require_session_token
from db.repositories.settings import read_tracking_enabled, save_tracking_enabled
from schemas.tracking import TrackingSchema
from db.database import engine

router = APIRouter(
    prefix="/settings/tracking",
    tags=["tracking"],
    dependencies=[Depends(require_session_token)]
)

@router.get("")
def get_tracking(
    session: Session = Depends(get_database_session)
    ) -> TrackingSchema:

    try:
        tracking_enabled = read_tracking_enabled(session)
        
    except SQLAlchemyError:
        raise HTTPException(
            status_code= 503,
            detail="Could not retrieve tracking status"
        )
        
    return {
        "enabled": tracking_enabled
    }

def persist_tracking_permission(enabled: bool) -> None:
    with Session(engine) as session:
        save_tracking_enabled(session, enabled)

@router.put("")
async def update_tracking(
    request: TrackingSchema,
    http_request: Request,
) -> TrackingSchema:
    tracker = http_request.app.state.app_tracker
    lock = http_request.app.state.tracking_lock

    async with lock:
        # Stop collection before saving a disabled preference.
        if not request.enabled:
            await tracker.stop()

        try:
            await asyncio.to_thread(
                persist_tracking_permission,
                request.enabled,
            )
        except SQLAlchemyError as exc:
            raise HTTPException(
                status_code=503,
                detail="Failed to save tracking preference",
            ) from exc

        # Start only after enabled permission is committed.
        if request.enabled:
            await tracker.start()

    return TrackingSchema(enabled=request.enabled)