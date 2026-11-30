import os
import sys
from pathlib import Path
from dotenv import load_dotenv


if not getattr(sys, "frozen", False):
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(env_path, override=False)


HOST: str = os.getenv("ULTRON_HOST", "127.0.0.1")
PORT: int = os.getenv("ULTRON_PORT", "8765")
DEBUG: bool = os.getenv("ULTRON_DEBUG", "false").lower() == "true"
SESSION_TOKEN: str = os.getenv("ULTRON_SESSION_TOKEN")


if SESSION_TOKEN is None or not SESSION_TOKEN.strip():
    raise RuntimeError("ULTRON SESSION TOKEN must be provided");