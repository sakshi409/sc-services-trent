"""updating sc_twai_response table reasponse_data column to JSONB

Revision ID: 7b58147f57b1
Revises: d79d7db46981
Create Date: 2025-07-18 21:32:00.683268

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


# revision identifiers, used by Alembic.
revision = '7b58147f57b1'
down_revision = 'd79d7db46981'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column('sc_twai_response', 'response_data', type_=JSONB, postgresql_using='response_data::jsonb')


def downgrade() -> None:
    op.alter_column('sc_twai_response', 'response_data', type_=sa.Text, postgresql_using='response_data::text')
