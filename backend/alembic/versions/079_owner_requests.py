"""owner requests and owner loop settings

Revision ID: 079
Revises: 078
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '079'
down_revision = '078'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('079_owner_requests.sql')


def downgrade() -> None:
    run_sql_file('079_owner_requests_down.sql')
