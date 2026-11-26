from ..database import Base

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import CheckConstraint, ForeignKey, Index

class Command(Base):
    __tablename__ = "commands"
    id: Mapped[str] = mapped_column(primary_key=True)
    surface: Mapped[str] = mapped_column()
    intent: Mapped[str] = mapped_column()
    status: Mapped[str] = mapped_column()
    result_json: Mapped[str | None] = mapped_column()
    
    created_at: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'success', 'needs_input', 'requires_confirmation','accepted', 'unsupported', 'failed', 'outcome_unknown')",
            name="ck_command_status"
        ),
        CheckConstraint("result_json IS NULL OR json_valid(result_json)", name="ck_command_result_json"),
        CheckConstraint("surface IN ('hud', 'dashboard')", name="ck_commands_surface"),
    )

class PendingAction(Base):
    __tablename__ = "pending_actions"
    id: Mapped[str] = mapped_column(primary_key=True)
    command_id: Mapped[str | None] = mapped_column(
        ForeignKey("commands.id", ondelete="set null")
    )
    action_type: Mapped[str] = mapped_column()
    arguments_json: Mapped[str] = mapped_column()
    preview_json: Mapped[str] = mapped_column()
    status: Mapped[str] = mapped_column(
        default="pending",
        server_default="pending"
    )
    expires_at: Mapped[str] = mapped_column()
    created_at: Mapped[str] = mapped_column()
    updated_at: Mapped[str] = mapped_column()
    
    __table_args__ = (
        Index("idx_pending_status_expiry", "status", "expires_at"),
        CheckConstraint(
                    "status IN ('pending', 'executing', 'succeeded', 'failed', 'cancelled', 'expired', 'outcome_unknown')",
                    name="ck_pending_action_status"
        ),
        CheckConstraint("json_valid(arguments_json)", name="ck_pending_action_arguments_json"),
        CheckConstraint("json_valid(preview_json)", name="ck_pending_action_preview_json"),
    )

class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"
    key: Mapped[str] = mapped_column(primary_key=True)
    route: Mapped[str] = mapped_column()
    request_hash: Mapped[str] = mapped_column()
    state: Mapped[str] = mapped_column()
    command_id: Mapped[str | None] = mapped_column(
        ForeignKey("commands.id", ondelete="set null")
    )
    http_status: Mapped[int | None]
    response_json: Mapped[str | None] = mapped_column()
    created_at: Mapped[str] = mapped_column()
    expires_at: Mapped[str] = mapped_column()
    
    __table_args__= (
        CheckConstraint(
                    "state IN ('pending', 'completed', 'outcome_unknown')",
                    name="ck_idempotency_record_state"
        ),
        CheckConstraint(
                    "response_json IS NULL OR json_valid(response_json)",
                    name="ck_idempotency_record_response_json"
        ),
        
    )