from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint

class StartupRun(Base):
    __tablename__ = "startup_runs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    login_session_key: Mapped[str] = mapped_column()
    app_id: Mapped[int] = mapped_column(ForeignKey("app_usage.id", ondelete="cascade"))
    status: Mapped[str] = mapped_column()
    error_code: Mapped[str | None] = mapped_column()
    created_at: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__=(
        UniqueConstraint("login_session_key", "app_id"),
        CheckConstraint("status IN ('claimed', 'launched', 'skipped_running', 'failed', 'outcome_unknown')", name="ck_startup_runs_status"),
    )