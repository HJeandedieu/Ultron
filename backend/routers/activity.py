from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError


from dependencies.auth import require_session_token
from dependencies.database import get_database_session
from db.repositories.activity import reload_activity
from schemas.activity import ActivityRecord

router = APIRouter(
    prefix="/logs",
    tags=["logs"],
    dependencies=[Depends(require_session_token)],
)

@router.get("")
def get_activity(
    session: Session = Depends(get_database_session)
) -> list[ActivityRecord]:
    
    try:
        activity = reload_activity(session)  
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database activity reload failed"
        )
        
        
    return activity