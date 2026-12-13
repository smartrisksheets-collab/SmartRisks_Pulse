"""accounts: Pulse use notice version, accepted time and browser

Revision ID: 086
Revises: 085
Create Date: 2026-12-13
"""

from app.db.migration_sql import run_sql_file

revision = '086'
down_revision = '085'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('086_account_notice.sql')


def downgrade() -> None:
    run_sql_file('086_account_notice_down.sql')
