"""creating sc-currency-lookup table

Revision ID: d79d7db46981
Revises: 608074fa3e68
Create Date: 2025-06-11 21:05:41.600126

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'd79d7db46981'
down_revision = '608074fa3e68'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'sc_currency_lookup',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('currency_exchange_rates', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('sc_currency_lookup')
