"""updating Search request table by adding include_summary column

Revision ID: 608074fa3e68
Revises: 0250a4fef37d
Create Date: 2025-06-10 21:55:45.063554

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '608074fa3e68'
down_revision = '0250a4fef37d'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('search_request', sa.Column('include_summary', sa.Boolean, nullable=True, default=False))


def downgrade() -> None:
    op.drop_column('search_request', 'include_summary')
