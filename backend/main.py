import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from alembic import command
from alembic.config import Config

import config
from db.database import engine
from routers import health
from routers import command as command_router
from routers import events as events_router
from routers import activity as activity_router

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_database_migrations() -> None:
    config_path = PROJECT_ROOT / "alembic.ini"

    if not config_path.is_file():
        raise RuntimeError(f"Alembic configuration missing: {config_path}")

    alembic_config = Config(str(config_path))
    command.upgrade(alembic_config, "head")
    
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await asyncio.to_thread(run_database_migrations)
        yield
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
    allow_methods=["GET", "POST"],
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

@app.get("/api")
def root_api() -> dict:
    return {"message": "Welcome to ULTRON API. What can we do for you!"}

    
if __name__ == "__main__":
    uvicorn.run(app, host=config.HOST, port=config.PORT)