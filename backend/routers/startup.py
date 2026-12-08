import asyncio
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


from db.database import engine
from db.repositories.startup import (
    InvalidStartupExecutable,
    InvalidStartupState,
    approve_startup_suggestion,
    disable_startup_suggestion,
    dismiss_startup_suggestion,
    get_startup_app,
    list_startup_apps,
)
from dependencies.auth import require_session_token
from dependencies.database import get_database_session
from schemas.startup import (
    StartupAppResponse,
    StartupToggleRequest,
)

router = APIRouter(
    prefix="/startup",
    tags = ["startup"],
    dependencies=[Depends(require_session_token)]
)


@router.get("/apps", response_model=list[StartupAppResponse])
def get_startup_apps(
    session: Session = Depends(get_database_session)
) -> list[StartupAppResponse]:

    try:
        return [
            StartupAppResponse.model_validate(app)
            for app in list_startup_apps(session)
        ]
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not load startup apps",
        ) from exc

def save_startup_decision(
    app_id: int,
    action: Literal["enable", "disable", "dismiss"],
) -> StartupAppResponse:

    with Session(engine) as session:
        with session.begin():
            if action == "enable":
                approve_startup_suggestion(session, app_id)
            elif action == "disable":
                disable_startup_suggestion(session, app_id)
            else:
                dismiss_startup_suggestion(session, app_id)

            response = StartupAppResponse.model_validate(
                get_startup_app(session, app_id)
            )
        return response

async def apply_startup_decision(
    request: Request,
    app_id: int,
    action: Literal["enable", "disable", "dismiss"],
) -> StartupAppResponse:
    try:
        async with request.app.state.startup_lock:
            return await asyncio.to_thread(
                save_startup_decision,
                app_id,
                action
            )
    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except InvalidStartupState as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except InvalidStartupExecutable as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not save startup decision"
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not save startup decision",
        ) from exc


@router.post("/toggle", response_model=StartupAppResponse)
async def toggle_startup_app(
    body: StartupToggleRequest,
    request: Request,
) -> StartupAppResponse:

    action = "enable" if body.enabled else "disable"

    return await apply_startup_decision(
        request,
        body.app_id,
        action,
    )

@router.post("/suggestions/{app_id}/dismiss", response_model=StartupAppResponse)
async def dismiss_startup_app(
    app_id: int,
    request: Request,
) -> StartupAppResponse:
    return await apply_startup_decision(request, app_id, "dismiss")
