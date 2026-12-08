import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response
)
from fastapi.middleware.cors import CORSMiddleware
from alembic import command
from alembic.config import Config
from sqlalchemy.orm import Session

import config
from db.database import engine
from routers import health
from routers import command as command_router
from routers import events as events_router
from routers import activity as activity_router
from routers import settings as settings_router
from routers import usage as usage_router
from routers import startup as startup_router
from daemon.app_tracker import AppTracker
from db.repositories.settings import read_tracking_enabled
from dependencies.auth import require_session_token

BACKEND_ROOT = Path(__file__).resolve().parent


def run_database_migrations() -> None:
    migration_directory = BACKEND_ROOT / "db" / "alembic"

    if not (migration_directory / "env.py").is_file():
        raise RuntimeError(
            f"Migration resources missing: {migration_directory}"
        )

    alembic_config = Config()

    alembic_config.set_main_option(
        "script_location",
        str(migration_directory).replace("%", "%%"),
    )

    command.upgrade(alembic_config, "head")

def load_tracking_permission() -> bool:
    with Session(engine) as session:
        return read_tracking_enabled(session)

@asynccontextmanager
async def lifespan(app: FastAPI):
    tracker = AppTracker()

    app.state.app_tracker = tracker
    app.state.tracking_lock = asyncio.Lock()
    app.state.startup_lock = asyncio.Lock()

    try:
        await asyncio.to_thread(run_database_migrations)

        tracking_enabled = await asyncio.to_thread(
            load_tracking_permission
        )

        if tracking_enabled:
            await tracker.start()

        yield
    finally:
        try:
            await tracker.stop()
        finally:
            await asyncio.to_thread(engine.dispose)

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[

        "http://localhost:5175",
        "http://127.0.0.1:5175",
        "https://tauri.localhost",
        "http://tauri.localhost",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["X-Ultron-Token", "Content-Type"],
)

app.include_router(
    health.router,
    prefix="/api",
)

app.include_router(
    command_router.router,
    prefix="/api"
)

app.include_router(events_router.router)

app.include_router(
    activity_router.router,
    prefix="/api"
)

app.include_router(
    settings_router.router,
    prefix="/api"
)

app.include_router(
    usage_router.router,
    prefix="/api",
)

app.include_router(
    startup_router.router,
    prefix="/api"
)

@app.post(
    "/api/internal/shutdown",
    status_code=202,
    dependencies=[Depends(require_session_token)],
    include_in_schema=False,
)
async def shutdown_backend(
    request: Request,
    background_tasks: BackgroundTasks
) -> Response:
    request_shutdown = getattr(
        request.app.state,
        "request_shutdown",
        None
    )

    if not callable(request_shutdown):
        raise HTTPException(
            status_code=503,
            detail="Shutdown control is unavailable. Use launcher.py"
        )

    async def signal_shutdown() -> None:
        request_shutdown()

    background_tasks.add_task(signal_shutdown)
    return Response(status_code=202)

@app.get("/api")
def root_api() -> dict:

    return {"message": "Welcome to ULTRON API. What can we do for you!"}


if __name__ == "__main__":
    uvicorn.run(app, host=config.HOST, port=config.PORT)
