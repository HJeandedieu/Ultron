from pydantic import BaseModel

class Health(BaseModel):
    status: str
    version: str
    api_version: str
    uptime_sec: int
    ai_mode: str
    capabilities: list[str]
    subsystems: dict