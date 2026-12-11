"""phase3_canonical_social_core

Revision ID: e2b5887464d5
Revises: 66490d2866b9
Create Date: 2026-12-11 18:59:09.898126+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2b5887464d5'
down_revision: Union[str, None] = '66490d2866b9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('comments', schema=None) as batch_op:
        batch_op.add_column(sa.Column('depth', sa.Integer(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('type', sa.Enum('TEXT', 'MEDIA', 'NOTICE', 'EVENT_SHARE', name='post_type', native_enum=False), nullable=False, server_default='text'))
        batch_op.add_column(sa.Column('body', sa.Text(), nullable=False, server_default=''))
        batch_op.add_column(sa.Column('language', sa.String(length=10), nullable=False, server_default='ne'))
        batch_op.add_column(sa.Column('source_type', sa.Enum('GLOBAL', 'COMMUNITY', 'GOVERNMENT_NOTICE', 'EVENT', name='post_source_type', native_enum=False), nullable=False, server_default='global'))
        batch_op.add_column(sa.Column('source_id', sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column('status', sa.Enum('DRAFT', 'PUBLISHED', 'REMOVED', name='post_status', native_enum=False), nullable=False, server_default='published'))
        batch_op.add_column(sa.Column('moderation_flags', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('media_attachments', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default='0'))
        batch_op.add_column(sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
        batch_op.alter_column('author_id',
               existing_type=sa.VARCHAR(length=36),
               nullable=True)
        batch_op.create_index(batch_op.f('ix_posts_source_id'), ['source_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_posts_source_type'), ['source_type'], unique=False)
        batch_op.create_index(batch_op.f('ix_posts_status'), ['status'], unique=False)
        batch_op.drop_constraint(batch_op.f('fk_posts_author_id_users'), type_='foreignkey')
        batch_op.create_foreign_key(batch_op.f('fk_posts_author_id_users'), 'users', ['author_id'], ['id'], ondelete='SET NULL')

    # Data migration: copy posts.content to posts.body
    op.execute("UPDATE posts SET body = content WHERE (body IS NULL OR body = '') AND content IS NOT NULL")

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.drop_column('content')

    with op.batch_alter_table('reactions', schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f('uq_reactions_user_comment'), type_='unique')
        batch_op.drop_constraint(batch_op.f('uq_reactions_user_post'), type_='unique')
        batch_op.create_unique_constraint('uq_reactions_user_comment_type', ['user_id', 'comment_id', 'reaction_type'])
        batch_op.create_unique_constraint('uq_reactions_user_post_type', ['user_id', 'post_id', 'reaction_type'])


def downgrade() -> None:
    with op.batch_alter_table('reactions', schema=None) as batch_op:
        batch_op.drop_constraint('uq_reactions_user_post_type', type_='unique')
        batch_op.drop_constraint('uq_reactions_user_comment_type', type_='unique')
        batch_op.create_unique_constraint(batch_op.f('uq_reactions_user_post'), ['user_id', 'post_id'])
        batch_op.create_unique_constraint(batch_op.f('uq_reactions_user_comment'), ['user_id', 'comment_id'])

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.add_column(sa.Column('content', sa.TEXT(), nullable=False, server_default=''))

    op.execute("UPDATE posts SET content = body WHERE content = '' AND body IS NOT NULL")

    with op.batch_alter_table('posts', schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f('fk_posts_author_id_users'), type_='foreignkey')
        batch_op.create_foreign_key(batch_op.f('fk_posts_author_id_users'), 'users', ['author_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_index(batch_op.f('ix_posts_status'))
        batch_op.drop_index(batch_op.f('ix_posts_source_type'))
        batch_op.drop_index(batch_op.f('ix_posts_source_id'))
        batch_op.alter_column('author_id',
               existing_type=sa.VARCHAR(length=36),
               nullable=False)
        batch_op.drop_column('deleted_at')
        batch_op.drop_column('is_deleted')
        batch_op.drop_column('media_attachments')
        batch_op.drop_column('moderation_flags')
        batch_op.drop_column('status')
        batch_op.drop_column('source_id')
        batch_op.drop_column('source_type')
        batch_op.drop_column('language')
        batch_op.drop_column('body')
        batch_op.drop_column('type')

    with op.batch_alter_table('comments', schema=None) as batch_op:
        batch_op.drop_column('deleted_at')
        batch_op.drop_column('is_deleted')
        batch_op.drop_column('depth')
