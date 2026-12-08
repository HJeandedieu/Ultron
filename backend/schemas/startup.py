from pydantic import BaseModel, ConfigDict, Field, StrictBool
from typing import Literal

class StartupAppResponse(BaseModel):
    id: int
    display_name: str
    exe_name: str
    exe_path: str
    total_focus_sec: int
    last_seen_at: str | None
    is_auto_start: bool
    suggestion_status: Literal[
        "none", "pending", "dismissed", "approved"
    ]
    launch_count_7d: int
    active_days_7d: int

class StartupAppRequest(BaseModel):
    app_id: int
    enabled: bool

class StartupToggleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_id: int = Field(gt=0)
    enabled: StrictBool