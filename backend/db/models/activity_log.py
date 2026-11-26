from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, CheckConstraint, Index

class ActivityLog(Base):
    __tablename__ = "activity_logs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    command_id: Mapped[str | None] = mapped_column(
        ForeignKey("commands.id", ondelete="set null")
    )
    action_type: Mapped[str] = mapped_column()
    summary: Mapped[str] = mapped_column()
    status: Mapped[str] = mapped_column()
    error_code: Mapped[str | None] = mapped_column()
    created_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        CheckConstraint(
                    "status IN ('success', 'failed', 'skipped', 'outcome_unknown')",
                    name="ck_activity_log_status"
        ),
        Index("idx_logs_time", created_at.desc(), id.desc()),
        Index("idx_logs_action_time", "action_type", created_at.desc(), id.desc()),
        
    )
