from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from db.repositories.app_usage import get_seven_day_usage
from dependencies.auth import require_session_token
from dependencies.database import get_database_session

router = APIRouter(
    prefix="/usage",
    tags=["usage"],
    dependencies=[Depends(require_session_token)],
)

@router.get("/seven-days")
def read_seven_day_usage(
    session: Session = Depends(get_database_session),
) -> dict:
    try:
        return get_seven_day_usage(session)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Could not load app usage",
        ) from exc