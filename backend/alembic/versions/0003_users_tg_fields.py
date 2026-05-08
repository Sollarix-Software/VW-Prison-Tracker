"""Add tg_id and tg_username to users

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-08
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('tg_id', sa.BigInteger(), nullable=True))
    op.add_column('users', sa.Column('tg_username', sa.String(128), nullable=True))
    op.create_unique_constraint('uq_users_tg_id', 'users', ['tg_id'])


def downgrade() -> None:
    op.drop_constraint('uq_users_tg_id', 'users', type_='unique')
    op.drop_column('users', 'tg_username')
    op.drop_column('users', 'tg_id')
