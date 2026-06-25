"""Add two columns run_id and is_deleted to the model_coefficient table

Revision ID: ca5ab2b422ec
Revises: 1b3d81c0a894
Create Date: 2023-04-11 17:45:39.557381

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from sqlalchemy.sql import false

# revision identifiers, used by Alembic.
revision = 'ca5ab2b422ec'
down_revision = '1b3d81c0a894'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('model_coefficients', sa.Column('run_id', sa.String(), server_default = None))
    op.add_column('model_coefficients', sa.Column('is_deleted', sa.Boolean, server_default = false()))

def downgrade() -> None:
    op.drop_column('model_coefficients', 'run_id')
    op.drop_column('model_coefficients', 'is_deleted')