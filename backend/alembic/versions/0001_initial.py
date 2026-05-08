"""Initial schema — all tables

Revision ID: 0001
Revises:
Create Date: 2026-05-08
"""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── bosses ────────────────────────────────────────────────────────────────
    op.create_table(
        'bosses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(128), nullable=False, unique=True),
        sa.Column('log_name', sa.String(256), nullable=False),
        sa.Column('cooldown_seconds', sa.Integer(), nullable=False),
        sa.Column('last_killed_at', sa.DateTime(timezone=True), nullable=True),
    )

    # ── boss_kills ────────────────────────────────────────────────────────────
    op.create_table(
        'boss_kills',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('boss_id', sa.Integer(), sa.ForeignKey('bosses.id'), nullable=False),
        sa.Column('killed_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('killed_by', sa.String(128), nullable=True),
    )

    # ── catacombs_types ───────────────────────────────────────────────────────
    op.create_table(
        'catacombs_types',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(256), nullable=False, unique=True),
        sa.Column('display_name', sa.String(256), nullable=False),
        sa.Column('color', sa.String(16), nullable=False, server_default='#a78bfa'),
    )

    # ── catacombs_runs ────────────────────────────────────────────────────────
    op.create_table(
        'catacombs_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('player_name', sa.String(128), nullable=False),
        sa.Column('catacomb_type_id', sa.Integer(),
                  sa.ForeignKey('catacombs_types.id'), nullable=False),
        sa.Column('duration_sec', sa.Integer(), nullable=False),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )

    # ── chat_activity ─────────────────────────────────────────────────────────
    op.create_table(
        'chat_activity',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('player_name', sa.String(128), nullable=False),
        sa.Column('message_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('last_message', sa.Text(), nullable=True),
        sa.UniqueConstraint('player_name', name='uq_chat_activity_player'),
    )

    # ── users ─────────────────────────────────────────────────────────────────
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('vime_id', sa.BigInteger(), nullable=False, unique=True),
        sa.Column('vime_username', sa.String(128), nullable=False),
        sa.Column('vime_rank', sa.String(64), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
    )

    # ── tg_subscriptions ──────────────────────────────────────────────────────
    op.create_table(
        'tg_subscriptions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('tg_id', sa.BigInteger(), nullable=False),
        sa.Column('boss_id', sa.Integer(), sa.ForeignKey('bosses.id'), nullable=False),
        sa.Column('notify_before_min', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.UniqueConstraint('tg_id', 'boss_id', name='uq_tg_subscription'),
    )


def downgrade() -> None:
    op.drop_table('tg_subscriptions')
    op.drop_table('users')
    op.drop_table('chat_activity')
    op.drop_table('catacombs_runs')
    op.drop_table('catacombs_types')
    op.drop_table('boss_kills')
    op.drop_table('bosses')
