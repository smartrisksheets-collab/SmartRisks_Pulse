"""owner answer bell: last seen time per user

Revision ID: 083
Revises: 082
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '083'
down_revision = '082'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('083_owner_answer_bell.sql')


def downgrade() -> None:
    run_sql_file('083_owner_answer_bell_down.sql')
