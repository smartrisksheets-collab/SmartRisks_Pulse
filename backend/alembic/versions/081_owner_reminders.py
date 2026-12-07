"""owner reminders and the daily summary

Revision ID: 081
Revises: 080
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '081'
down_revision = '080'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('081_owner_reminders.sql')


def downgrade() -> None:
    run_sql_file('081_owner_reminders_down.sql')
