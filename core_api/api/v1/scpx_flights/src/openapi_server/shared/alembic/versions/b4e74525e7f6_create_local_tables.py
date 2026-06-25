"""create local tables

Revision ID: b4e74525e7f6
Revises: 2f898e224b89
Create Date: 2022-12-08 16:18:13.523308

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'b4e74525e7f6'
down_revision = '2f898e224b89'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('search_request',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('agg_level', sa.String(), nullable=False),
    sa.Column('origin', sa.String(), nullable=False),
    sa.Column('destination', sa.String(), nullable=False),
    sa.Column('departure_date', sa.Date(), nullable=False),
    sa.Column('search_class', sa.ARRAY(sa.String()), nullable=False),
    sa.Column('carrier', sa.ARRAY(sa.String()), nullable=True),
    sa.Column('min_stops', sa.Integer(), nullable=True),
    sa.Column('max_stops', sa.Integer(), nullable=True),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('is_one_way', sa.Integer(), nullable=True),
    sa.Column('return_date', sa.Date(), nullable=True),
    sa.Column('page',sa.Integer(),nullable=False),
    sa.Column('size',sa.Integer(),nullable=False),
    sa.Column('locale',sa.String(),nullable=False),
    sa.Column('model_version',sa.Float(),nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint("agg_level","origin","destination","departure_date","search_class","carrier","min_stops"
    ,"max_stops","user_id","status","is_one_way","return_date","page","size","locale","model_version",name="temp_name"),
    ),
    op.create_table('scfi_price_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response_data', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    ),
    op.create_table('scfi_score_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('scfi_trend_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('scfi_trend_summary_response',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('response', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('user_id', sa.String(), nullable=False),
    sa.Column('search_id',sa.Integer(),sa.ForeignKey('search_request.id'), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    ### end Alembic commands ###


def downgrade() -> None:
    op.drop_table('scfi_price_response')
    op.drop_table('scfi_score_response')
    op.drop_table('scfi_trend_response')
    op.drop_table('scfi_trend_summary_response')
    op.drop_table('search_request')