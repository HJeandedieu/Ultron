"""add missing phase 1 constraints and indexes

Revision ID: a1e87d8eb3f7
Revises: f015d71b36db
Create Date: 2026-11-26 08:32:03.531297

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1e87d8eb3f7'
down_revision: Union[str, Sequence[str], None] = 'f015d71b36db'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CHECKS = {
    "settings": [
        ("ck_settings_value_json", "json_valid(value_json)"),
    ],
    "app_usage": [
        ("ck_app_usage_total_focus_sec", "total_focus_sec >= 0"),
        ("ck_app_usage_is_auto_start", "is_auto_start IN (0,1)"),
        (
            "ck_app_usage_is_suggestion_status",
            "suggestion_status IN ('none','pending','approved','dismissed')",
        ),
    ],
    "app_launch_events": [
        ("ck_app_launch_events_pid", "pid > 0"),
    ],
    "app_focus_sessions": [
        ("ck_app_focus_session_focus_sec", "focus_sec >= 0"),
    ],
    "startup_runs": [
        (
            "ck_startup_runs_status",
            "status IN ('claimed','launched','skipped_running','failed','outcome_unknown')",
        ),
    ],
    "approved_roots": [
        ("ck_approved_roots_kind", "kind IN ('music','files','notes')"),
        ("ck_approved_roots_enabled", "enabled IN (0,1)"),
    ],
    "local_tracks": [
        (
            "ck_local_tracks_duration_sec",
            "duration_sec IS NULL OR duration_sec >= 0",
        ),
        ("ck_local_tracks_size_bytes", "size_bytes >= 0"),
        ("ck_local_tracks_available", "available IN (0,1)"),
    ],
    "local_files": [
        ("ck_local_files_size_bytes", "size_bytes >= 0"),
        ("ck_local_files_available", "available IN (0,1)"),
    ],
    "local_documents": [
        ("ck_local_documents_format", "format IN ('md','docx')"),
    ],
    "commands": [
        ("ck_commands_surface", "surface IN ('hud','dashboard')"),
        (
            "ck_command_status",
            "status IN ('pending','success','needs_input','requires_confirmation',"
            "'accepted','unsupported','failed','outcome_unknown')",
        ),
        (
            "ck_command_result_json",
            "result_json IS NULL OR json_valid(result_json)",
        ),
    ],
    "pending_actions": [
        ("ck_pending_action_arguments_json", "json_valid(arguments_json)"),
        ("ck_pending_action_preview_json", "json_valid(preview_json)"),
        (
            "ck_pending_action_status",
            "status IN ('pending','executing','succeeded','failed',"
            "'cancelled','expired','outcome_unknown')",
        ),
    ],
    "idempotency_records": [
        (
            "ck_idempotency_record_state",
            "state IN ('pending','completed','outcome_unknown')",
        ),
        (
            "ck_idempotency_record_response_json",
            "response_json IS NULL OR json_valid(response_json)",
        ),
    ],
    "jobs": [
        ("ck_jobs_kind", "kind IN ('music_scan','file_scan')"),
        (
            "ck_jobs_status",
            "status IN ('queued','running','succeeded','failed','cancelled')",
        ),
        ("ck_jobs_processed", "processed >= 0"),
        ("ck_jobs_total", "total IS NULL OR total >= 0"),
        ("ck_jobs_result_json", "result_json IS NULL OR json_valid(result_json)"),
        ("ck_jobs_error_json", "error_json IS NULL OR json_valid(error_json)"),
    ],
    "timers": [
        ("ck_timers_status", "status IN ('scheduled','fired','cancelled')"),
    ],
    "activity_logs": [
        (
            "ck_activity_log_status",
            "status IN ('success','failed','skipped','outcome_unknown')",
        ),
    ],
}


def upgrade() -> None:
    for table_name, checks in CHECKS.items():
        with op.batch_alter_table(table_name) as batch_op:
            for constraint_name, expression in checks:
                batch_op.create_check_constraint(
                    constraint_name,
                    expression,
                )

    op.create_index(
        "idx_tracks_title",
        "local_tracks",
        [sa.text("title COLLATE NOCASE"), "id"],
    )

    op.create_index(
        "idx_files_root_name",
        "local_files",
        ["root_id", sa.text("name COLLATE NOCASE"), "id"],
    )


def downgrade() -> None:
    op.drop_index("idx_files_root_name", table_name="local_files")
    op.drop_index("idx_tracks_title", table_name="local_tracks")

    for table_name, checks in reversed(list(CHECKS.items())):
        with op.batch_alter_table(table_name) as batch_op:
            for constraint_name, _ in reversed(checks):
                batch_op.drop_constraint(
                    constraint_name,
                    type_="check",
                )
