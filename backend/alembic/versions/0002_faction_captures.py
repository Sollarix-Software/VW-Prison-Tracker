"""Add faction_captures table

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-08
"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'faction_captures',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('faction_name', sa.String(128), nullable=False),
        sa.Column('point_name', sa.String(256), nullable=False),
        sa.Column('captured_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('duration_hours', sa.Integer(), nullable=False, server_default='2'),
    )
    op.create_index('ix_faction_captures_captured_at', 'faction_captures', ['captured_at'])
    op.create_index('ix_faction_captures_faction', 'faction_captures', ['faction_name'])


def downgrade() -> None:
    op.drop_table('faction_captures')
