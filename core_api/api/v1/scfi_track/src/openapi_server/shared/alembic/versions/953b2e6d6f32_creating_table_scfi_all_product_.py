"""creating table scfi all product response (saving price, score, trend, summary responses)

Revision ID: 953b2e6d6f32
Revises: 70af09596b7f
Create Date: 2024-01-17 13:13:22.667049

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '953b2e6d6f32'
down_revision = '70af09596b7f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('scfi_all_product_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('price_response_data', sa.String(), nullable=False),
    sa.Column('score_response_data', sa.String(), nullable=False),
    sa.Column('trend_response_data', sa.String(), nullable=False),
    sa.Column('summary_response_data', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.Column('app', sa.String(), nullable=True, default='app'),
    sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('scfi_all_product_response')
