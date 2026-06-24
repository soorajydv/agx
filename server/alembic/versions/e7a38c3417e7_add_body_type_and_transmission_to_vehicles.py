"""add body_type and transmission to vehicles

Revision ID: e7a38c3417e7
Revises: 2cc97f1950a1
Create Date: 2026-06-24 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7a38c3417e7'
down_revision: Union[str, None] = '2cc97f1950a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('vehicles', sa.Column('body_type', sa.String(length=50), nullable=True))
    op.add_column('vehicles', sa.Column('transmission', sa.String(length=50), nullable=True))
    op.create_index(op.f('ix_vehicles_body_type'), 'vehicles', ['body_type'], unique=False)
    op.create_index(op.f('ix_vehicles_transmission'), 'vehicles', ['transmission'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_vehicles_transmission'), table_name='vehicles')
    op.drop_index(op.f('ix_vehicles_body_type'), table_name='vehicles')
    op.drop_column('vehicles', 'transmission')
    op.drop_column('vehicles', 'body_type')
