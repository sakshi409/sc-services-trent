"""upgrading search_request tables by adding column name as app

Revision ID: 7d26827bfdb3
Revises: 7860bcdbfc13
Create Date: 2023-12-21 16:25:27.617917

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '7d26827bfdb3'
down_revision = '7860bcdbfc13'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('search_request', sa.Column('app', sa.String(), nullable=True, default='app'))
    op.add_column('scfi_price_response', sa.Column('app', sa.String(), nullable=True, default='app'))
    op.add_column('scfi_score_response', sa.Column('app', sa.String(), nullable=True, default='app'))
    op.add_column('scfi_trend_response', sa.Column('app', sa.String(), nullable=True, default='app'))
    op.add_column('scfi_trend_summary_response', sa.Column('app', sa.String(), nullable=True, default='app'))



def downgrade() -> None:
    op.drop_column('search_request', 'app')
    op.drop_column('scfi_price_response', 'app')
    op.drop_column('scfi_score_response', 'app')
    op.drop_column('scfi_trend_response', 'app')
    op.drop_column('scfi_trend_summary_response', 'app')
