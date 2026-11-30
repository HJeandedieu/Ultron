from sqlalchemy.orm import Session
from sqlalchemy import select

from db.models.activity_log import ActivityLog;

def reload_activity(session: Session):
    statement = select(ActivityLog).order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc()).limit(50)
    
    activity = session.scalars(statement).all()
    
    return activity