"""owner responses and risk team review

Revision ID: 080
Revises: 079
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '080'
down_revision = '079'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('080_owner_responses.sql')


def downgrade() -> None:
    run_sql_file('080_owner_responses_down.sql')
