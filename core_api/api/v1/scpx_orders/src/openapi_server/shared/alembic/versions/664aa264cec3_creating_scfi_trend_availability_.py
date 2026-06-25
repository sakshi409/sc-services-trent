"""Creating scfi Trend Availability Response

Revision ID: 664aa264cec3
Revises: 7b58147f57b1
Create Date: 2026-02-12 18:39:52.867715

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '664aa264cec3'
down_revision = '7b58147f57b1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('scfi_trend_availability_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('app', sa.String(), nullable=True, default='app'),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('scfi_trend_availability_response')