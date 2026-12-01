"""owner emails on the Dept/Risk Owner list

Revision ID: 078
Revises: 077
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '078'
down_revision = '077'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('078_owner_emails.sql')


def downgrade() -> None:
    run_sql_file('078_owner_emails_down.sql')
