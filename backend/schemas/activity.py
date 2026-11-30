from pydantic import BaseModel, ConfigDict
from typing import Literal

class ActivityRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    command_id: str | None
    action_type: str
    summary: str
    status: Literal["success", "failed", "skipped", "outcome_unknown"]
    error_code: str | None
    created_at: str