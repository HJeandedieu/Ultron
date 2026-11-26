import time
import secrets
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from alembic import command
from alembic.config import Config

import config
from db.database import engine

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
    allow_methods=["GET"],
    allow_headers=["X-Ultron-Token", "Content-Type"],
)

class Health(BaseModel):
    status: str
    version: str
    api_version: str
    uptime_sec: int
    ai_mode: str
    capabilities: list[str]
    subsystems: dict
    
    
STARTED_AT = time.monotonic()

token_header = APIKeyHeader(
    name = "X-Ultron-Token",
    auto_error=False
)
    
def require_session_token(
    submitted_token: str | None = Depends(token_header)
):
    if submitted_token is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid session token"
        )
        
    if not submitted_token:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid session token"
        )
    if not secrets.compare_digest(submitted_token, config.SESSION_TOKEN):
        raise HTTPException(
            status_code=401,
            detail="Invalid Session Token"
        )
        
    
@app.get("/api")
def root_api() -> dict:
    return {"message": "Welcome to ULTRON API. What can we do for you!"}

@app.get(
    "/api/health",
    dependencies=[Depends(require_session_token)],
)
def health_api() -> Health:
    return {
        "status": "ok",
        "version": "0.1.0",
        "api_version": "v1",
        "uptime_sec": int(time.monotonic() - STARTED_AT),
        "ai_mode": "offline",
        "capabilities": [],
        "subsystems":{}
    }
    
if __name__ == "__main__":
    uvicorn.run(app, host=config.HOST, port=config.PORT)