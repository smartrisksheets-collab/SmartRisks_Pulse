"""snapshots_monthly.high_risk_basis: which rule counted high_risk_count

Revision ID: 085
Revises: 084
Create Date: 2026-12-12
"""

from app.db.migration_sql import run_sql_file

revision = '085'
down_revision = '084'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('085_snapshot_high_risk_basis.sql')


def downgrade() -> None:
    run_sql_file('085_snapshot_high_risk_basis_down.sql')
