from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, ForeignKey, Index, text

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column()
    root_id: Mapped[int | None] = mapped_column(
        ForeignKey("approved_roots.id", ondelete="set null")
    )
    status: Mapped[str] = mapped_column()
    processed: Mapped[int] = mapped_column(
        default=0,
        server_default=text("0")
    )
    total: Mapped[int | None] = mapped_column()
    result_json: Mapped[str | None] = mapped_column()
    
    error_json: Mapped[str | None] = mapped_column()
    created_at: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        Index("idx_jobs_status", "status", "created_at"),
        CheckConstraint(
            "kind IN ('music_scan', 'file_scan')",
            name="ck_jobs_kind"
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="ck_jobs_status"
        ),
        CheckConstraint("processed >= 0", name="ck_jobs_processed"),
        CheckConstraint(
            "total IS NULL or total >=0",
            name="ck_jobs_total"
        ),
        CheckConstraint(
            "result_json IS NULL or json_valid(result_json)",
            name="ck_jobs_result_json"
        ),
        CheckConstraint(
            "error_json is NULL or json_valid(error_json)",
            name="ck_jobs_error_json"
        )
    )