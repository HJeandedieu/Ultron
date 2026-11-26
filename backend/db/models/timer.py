from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, Index

class Timer(Base):
    __tablename__ = "timers"
    id: Mapped[str] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column()
    due_at: Mapped[str] = mapped_column()
    status: Mapped[str] = mapped_column(
        default="scheduled",
        server_default="scheduled"
    )
    created_at: Mapped[str] = mapped_column()
    fired_at: Mapped[str | None] = mapped_column()
    
    __table_args__ = (
        Index("idx_timers_due", "status", "due_at"),
        CheckConstraint(
            "status IN ('scheduled', 'fired', 'cancelled')",
            name="ck_timers_status"
        ),
    )
