"""user limit default 5

Revision ID: 077
Revises: 076
Create Date: 2026-11-30
"""

from app.db.migration_sql import run_sql_file

revision = '077'
down_revision = '076'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('077_user_limit_5.sql')


def downgrade() -> None:
    run_sql_file('077_user_limit_5_down.sql')
