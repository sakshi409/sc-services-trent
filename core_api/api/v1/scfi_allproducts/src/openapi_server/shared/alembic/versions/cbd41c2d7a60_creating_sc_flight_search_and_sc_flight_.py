"""Creating sc_flight_search and sc_flight_respose tables for meeting api

Revision ID: cbd41c2d7a60
Revises: b655e058ac7c
Create Date: 2025-05-01 13:46:52.291138

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cbd41c2d7a60'
down_revision = 'b655e058ac7c'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'sc_flight_search',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('raw_request', sa.String(), nullable=False),
        sa.Column('request_hash', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('app', sa.String(), nullable=False,  default='app'),
        sa.PrimaryKeyConstraint('id'),
    ),
    op.create_table(
        'sc_flight_response',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column('response_data', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('app', sa.String(), nullable=False),
        sa.Column('search_id', sa.Integer(), sa.ForeignKey('sc_flight_search.id'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('sc_flight_response')
    op.drop_table('sc_flight_search')
