from pydantic import BaseModel, StringConstraints, Field, ConfigDict
from typing import Literal, Annotated

NonEmptyPrompt = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]

class EmptyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

class CommandRequest(BaseModel):
    prompt: NonEmptyPrompt
    surface: Literal["dashboard", "hud"]

    
class SystemStatusPayload(BaseModel):
    cpu_percent: float = Field(ge=0.0, le=100.0)
    ram_used_bytes: int
    ram_total_bytes: int
    battery_percent: float | None = Field(ge=0.0, le=100.0)
    
    
class CommandResponse(BaseModel):
    command_id: str
    status: Literal["success", "needs_input", "requires_confirmation", "accepted", "unsupported", "failed", "outcome_unknown"]
    intent: Literal["SYSTEM_STATUS", "UNKNOWN"]
    reply: str
    card_type: Literal["TEXT_REPLY", "MUSIC_PLAYER", "STARTUP_PROMPT", "FILE_RESULTS", "SYSTEM_STATUS", "ACTION_PREVIEW", "JOB_STATUS"]
    payload: SystemStatusPayload | EmptyPayload
    warnings: list[str] = Field(default_factory=list)