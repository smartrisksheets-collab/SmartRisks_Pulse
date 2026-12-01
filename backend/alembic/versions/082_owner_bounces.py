"""owner email bounces from the Resend webhook

Revision ID: 082
Revises: 081
Create Date: 2026-12-01
"""

from app.db.migration_sql import run_sql_file

revision = '082'
down_revision = '081'
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file('082_owner_bounces.sql')


def downgrade() -> None:
    run_sql_file('082_owner_bounces_down.sql')
