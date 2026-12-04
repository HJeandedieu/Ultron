import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import select

from db.models.settings import Setting

def read_tracking_enabled(
    session: Session
) -> bool:
    tracking_enabled = session.get(Setting, "tracking_enabled");
    
    if tracking_enabled:
        value = json.loads(tracking_enabled.value_json)
        
        if isinstance(value, bool) and value == True:
            return True
        
    return False


def save_tracking_enabled(
    session: Session,
    value: bool,
) -> None:
    with session.begin():
        stmt = select(Setting).where(Setting.key == "tracking_enabled");
        tracking_enabled = session.scalar(stmt)
        value = json.dumps(value)
        timestamp = (
                    datetime.now(timezone.utc)
                    .isoformat(timespec="milliseconds")
                    .replace("+00:00", "Z")
            )
        
        if tracking_enabled:
            tracking_enabled.value_json = value
            tracking_enabled.updated_at = timestamp
            session.flush()
        else:
            new_setting = Setting(
                key = "tracking_enabled",
                value_json = value,
                updated_at = timestamp
            )
            
            session.add(new_setting)
            session.flush()