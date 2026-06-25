"""create scfi Amadeus response table

Revision ID: b655e058ac7c
Revises: 953b2e6d6f32
Create Date: 2025-03-20 14:26:08.288846

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b655e058ac7c'
down_revision = '953b2e6d6f32'
branch_labels = None
depends_on = None



def upgrade() -> None:
    op.create_table('scfi_amadeus_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response_data', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.Column('app', sa.String(), nullable=True, default='app'),
    sa.PrimaryKeyConstraint('id')
    ),


def downgrade() -> None:
    op.drop_table('scfi_amadeus_response')
