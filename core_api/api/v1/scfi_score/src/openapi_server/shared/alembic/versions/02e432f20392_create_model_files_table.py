"""create model_files table

Revision ID: 02e432f20392
Revises: b4e74525e7f6
Create Date: 2022-12-19 12:14:50.372176

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '02e432f20392'
down_revision = 'b4e74525e7f6'
branch_labels = None
depends_on = None

def upgrade() -> None:
    
    op.create_table('model_coefficients',
    sa.Column('id', sa.Integer, nullable = False),
    sa.Column('carrier', sa.String, nullable = False),
    sa.Column('origin', sa.String, nullable = False),
    sa.Column('destination', sa.String, nullable = False),
    sa.Column('search_class', sa.String, nullable = False),
    sa.Column('is_one_way', sa.Integer, nullable = False),
    sa.Column('currency', sa.String, nullable = False),
    sa.Column('type', sa.String, nullable = False),
    sa.Column('Intercept', sa.Float, nullable = False),
    sa.Column('coefDate', sa.Float, nullable = False),
    sa.Column('coefDOW', sa.Float, nullable = False),
    sa.Column('coefDTD', sa.Float, nullable = False),
    sa.Column('v_season_1', sa.Float, nullable = False),
    sa.Column('v_season_2', sa.Float, nullable = False),
    sa.Column('v_season_3', sa.Float, nullable = False),
    sa.Column('v_season_4', sa.Float, nullable = False),
    sa.Column('v_season_5', sa.Float, nullable = False),
    sa.Column('dep_sin_1', sa.Float, nullable = False),
    sa.Column('dep_sin_2', sa.Float, nullable = False),
    sa.Column('dep_sin_3', sa.Float, nullable = False),
    sa.Column('dep_sin_4', sa.Float, nullable = False),
    sa.Column('dep_sin_5', sa.Float, nullable = False),
    sa.Column('dep_sin_6', sa.Float, nullable = False),
    sa.Column('dep_sin_7', sa.Float, nullable = False),
    sa.Column('dep_sin_8', sa.Float, nullable = False),
    sa.Column('dep_sin_9', sa.Float, nullable = False),
    sa.Column('dep_sin_10', sa.Float, nullable = False),
    sa.Column('dep_sin_11', sa.Float, nullable = False),
    sa.Column('dep_sin_12', sa.Float, nullable = False),
    sa.Column('dep_sin_13', sa.Float, nullable = False),
    sa.Column('dep_sin_14', sa.Float, nullable = False),
    sa.Column('dep_sin_15', sa.Float, nullable = False),
    sa.Column('dep_cos_1', sa.Float, nullable = False),
    sa.Column('dep_cos_2', sa.Float, nullable = False),
    sa.Column('dep_cos_3', sa.Float, nullable = False),
    sa.Column('dep_cos_4', sa.Float, nullable = False),
    sa.Column('dep_cos_5', sa.Float, nullable = False),
    sa.Column('dep_cos_6', sa.Float, nullable = False),
    sa.Column('dep_cos_7', sa.Float, nullable = False),
    sa.Column('dep_cos_8', sa.Float, nullable = False),
    sa.Column('dep_cos_9', sa.Float, nullable = False),
    sa.Column('dep_cos_10', sa.Float, nullable = False),
    sa.Column('dep_cos_11', sa.Float, nullable = False),
    sa.Column('dep_cos_12', sa.Float, nullable = False),
    sa.Column('dep_cos_13', sa.Float, nullable = False),
    sa.Column('dep_cos_14', sa.Float, nullable = False),
    sa.Column('dep_cos_15', sa.Float, nullable = False),
    sa.Column('dtd_sin_1', sa.Float, nullable = False),
    sa.Column('dtd_sin_2', sa.Float, nullable = False),
    sa.Column('dtd_sin_3', sa.Float, nullable = False),
    sa.Column('dtd_sin_4', sa.Float, nullable = False),
    sa.Column('dtd_sin_5', sa.Float, nullable = False),
    sa.Column('dtd_sin_6', sa.Float, nullable = False),
    sa.Column('dtd_sin_7', sa.Float, nullable = False),
    sa.Column('dtd_sin_8', sa.Float, nullable = False),
    sa.Column('dtd_sin_9', sa.Float, nullable = False),
    sa.Column('dtd_sin_10', sa.Float, nullable = False),
    sa.Column('dtd_sin_11', sa.Float, nullable = False),
    sa.Column('dtd_sin_12', sa.Float, nullable = False),
    sa.Column('dtd_sin_13', sa.Float, nullable = False),
    sa.Column('dtd_sin_14', sa.Float, nullable = False),
    sa.Column('dtd_sin_15', sa.Float, nullable = False),
    sa.Column('dtd_cos_1', sa.Float, nullable = False),
    sa.Column('dtd_cos_2', sa.Float, nullable = False),
    sa.Column('dtd_cos_3', sa.Float, nullable = False),
    sa.Column('dtd_cos_4', sa.Float, nullable = False),
    sa.Column('dtd_cos_5', sa.Float, nullable = False),
    sa.Column('dtd_cos_6', sa.Float, nullable = False),
    sa.Column('dtd_cos_7', sa.Float, nullable = False),
    sa.Column('dtd_cos_8', sa.Float, nullable = False),
    sa.Column('dtd_cos_9', sa.Float, nullable = False),
    sa.Column('dtd_cos_10', sa.Float, nullable = False),
    sa.Column('dtd_cos_11', sa.Float, nullable = False),
    sa.Column('dtd_cos_12', sa.Float, nullable = False),
    sa.Column('dtd_cos_13', sa.Float, nullable = False),
    sa.Column('dtd_cos_14', sa.Float, nullable = False),
    sa.Column('dtd_cos_15', sa.Float, nullable = False),
    sa.Column('version', sa.Float),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('season_definition',
    sa.Column('departuredate',sa.String, nullable=False),
    sa.Column('season',sa.String, nullable=False),
    sa.Column('idseason',sa.String, nullable=False),
    sa.PrimaryKeyConstraint('departuredate')
    )


def downgrade() -> None:
    op.drop_table('model_coefficients')
    op.drop_table('season_definition')
