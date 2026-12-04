"""Prevent duplicate focus intervals

Revision ID: 6d6252fe067d
Revises: a1e87d8eb3f7
Create Date: 2026-12-03 14:30:14.898475

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6d6252fe067d'
down_revision: Union[str, Sequence[str], None] = 'a1e87d8eb3f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("app_focus_sessions") as batch_op:
        batch_op.create_unique_constraint(
            "uq_focus_app_interval",
            ["app_id", "started_at", "ended_at"],
        )

def downgrade() -> None:
    with op.batch_alter_table("app_focus_sessions") as batch_op: 
        batch_op.drop_constraint(
            "uq_focus_app_interval",
            type_="unique"
        )
