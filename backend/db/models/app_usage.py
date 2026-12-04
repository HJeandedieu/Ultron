from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, Index, text

class AppUsage(Base):
    __tablename__ = "app_usage"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    exe_name: Mapped[str] = mapped_column()
    display_name: Mapped[str] = mapped_column()
    exe_path: Mapped[str] = mapped_column()
    path_key: Mapped[str] = mapped_column(unique=True)
    total_focus_sec: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        server_default=text("0")
    )
    last_seen_at: Mapped[str | None] = mapped_column()
    is_auto_start: Mapped[int] = mapped_column(
        nullable=False,
        default=0,
        server_default=text("0")
    )
    suggestion_status: Mapped[str] = mapped_column(
        default='none',
        server_default="none"
    )
    suggestion_updated_at: Mapped[str | None]
    created_at: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__= (
        CheckConstraint("total_focus_sec >= 0", name="ck_app_usage_total_focus_sec"),
        CheckConstraint("is_auto_start in (0,1)", name="ck_app_usage_is_auto_start"),
        CheckConstraint("suggestion_status in ('none', 'pending', 'approved', 'dismissed')", name="ck_app_usage_is_suggestion_status"),
    )


class AppLaunchEvent(Base):
    __tablename__ = "app_launch_events"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_usage.id", ondelete="cascade"))
    pid: Mapped[int] = mapped_column(
        nullable=False,
        )
    process_created_at: Mapped[str] = mapped_column()
    observed_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        UniqueConstraint("app_id", "pid", "process_created_at"),
        CheckConstraint("pid > 0", name="ck_app_launch_events_pid"),
        Index("idx_launch_app_time", "app_id", "observed_at"),
    )

class AppFocusSession(Base):
    __tablename__ = "app_focus_sessions"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("app_usage.id", ondelete="cascade"))
    started_at: Mapped[str] = mapped_column()
    ended_at: Mapped[str] = mapped_column()
    focus_sec: Mapped[int] = mapped_column(
        nullable=False
    )
    
    __table_args__=(
        CheckConstraint("ended_at >= started_at", name="ck_app_focus_Session"),
        CheckConstraint("focus_sec >= 0", name="ck_app_focus_session_focus_sec"),
        UniqueConstraint(
            "app_id",
            "started_at",
            "ended_at",
            name="uq_focus_app_interval"
        ),
        Index("idx_focus_app_time", "app_id", "started_at")
    )

