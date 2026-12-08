"""public form submission reference (EXT-YYYY-NNNN)

Revision ID: 084
Revises: 083
Create Date: 2026-12-08
"""

from app.db.migration_sql import run_sql_file

revision = '084'
down_revision = '083'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('084_external_reference.sql')


def downgrade() -> None:
    run_sql_file('084_external_reference_down.sql')
