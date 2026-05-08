"""Add tg_group_chats, group_subscriptions, notify_when

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-08
"""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Добавляем notify_when в личные подписки
    op.add_column(
        'tg_subscriptions',
        sa.Column('notify_when', sa.String(16), nullable=False, server_default='always'),
    )

    # 2. Таблица групповых чатов
    op.create_table(
        'tg_group_chats',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('chat_id', sa.BigInteger(), nullable=False, unique=True),
        sa.Column('chat_title', sa.String(256), nullable=False),
        sa.Column('chat_username', sa.String(128), nullable=True),
        sa.Column('is_admin_verified', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('registered_by_tg_id', sa.BigInteger(), nullable=False),
        sa.Column('notify_mode', sa.String(16), nullable=False, server_default='simple'),
        sa.Column('notify_before_min', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_tg_group_chats_user_id', 'tg_group_chats', ['user_id'])
    op.create_index('ix_tg_group_chats_chat_id', 'tg_group_chats', ['chat_id'])

    # 3. Детальные подписки группы
    op.create_table(
        'group_subscriptions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('group_chat_id', sa.Integer(), sa.ForeignKey('tg_group_chats.id', ondelete='CASCADE'), nullable=False),
        sa.Column('boss_id', sa.Integer(), sa.ForeignKey('bosses.id', ondelete='CASCADE'), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('notify_before_min', sa.Integer(), nullable=False, server_default='10'),
        sa.Column('thread_id', sa.BigInteger(), nullable=True),
        sa.UniqueConstraint('group_chat_id', 'boss_id', name='uq_group_sub'),
    )
    op.create_index('ix_group_subs_group_id', 'group_subscriptions', ['group_chat_id'])


def downgrade() -> None:
    op.drop_index('ix_group_subs_group_id', table_name='group_subscriptions')
    op.drop_table('group_subscriptions')
    op.drop_index('ix_tg_group_chats_chat_id', table_name='tg_group_chats')
    op.drop_index('ix_tg_group_chats_user_id', table_name='tg_group_chats')
    op.drop_table('tg_group_chats')
    op.drop_column('tg_subscriptions', 'notify_when')
