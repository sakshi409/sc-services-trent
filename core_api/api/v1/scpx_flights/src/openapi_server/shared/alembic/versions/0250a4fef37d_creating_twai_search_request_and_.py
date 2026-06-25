"""Creating Twai Search request and response tables

Revision ID: 0250a4fef37d
Revises: cbd41c2d7a60
Create Date: 2025-06-10 14:43:36.716167

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0250a4fef37d'
down_revision = 'cbd41c2d7a60'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'sc_twai_search_request',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('raw_request', sa.String(), nullable=False),
        sa.Column('request_hash', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    ),
    op.create_table(
        'sc_twai_response',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column('response_data', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('search_id', sa.Integer(), sa.ForeignKey('sc_twai_search_request.id'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('sc_twai_response')
    op.drop_table('sc_twai_search_request')
