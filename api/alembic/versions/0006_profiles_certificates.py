"""profiles_certificates

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-20 20:09:54.861698

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('certificates',
    sa.Column('code', sa.Text(), nullable=False),
    sa.Column('student_id', sa.BigInteger(), nullable=False),
    sa.Column('course_id', sa.Text(), nullable=True),
    sa.Column('student_name', sa.Text(), nullable=False),
    sa.Column('course_title', sa.Text(), nullable=False),
    sa.Column('issued_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("code ~ '^[a-zA-Z0-9_-]{22}$'", name=op.f('certificates_code_check')),
    sa.CheckConstraint('char_length(student_name) BETWEEN 2 AND 120 AND char_length(course_title) BETWEEN 3 AND 120', name=op.f('certificates_snapshot_check')),
    sa.CheckConstraint('revoked_at IS NULL OR revoked_at>=issued_at', name=op.f('certificates_revocation_check')),
    sa.ForeignKeyConstraint(['course_id'], ['courses.id'], name=op.f('certificates_course_id_fkey'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['student_id'], ['students.id'], name=op.f('certificates_student_id_fkey'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('code', name=op.f('certificates_pkey')),
    sa.UniqueConstraint('student_id', 'course_id', name=op.f('certificates_student_id_course_id_key'))
    )
    op.create_index(op.f('certificates_course_id_idx'), 'certificates', ['course_id'], unique=False)
    op.create_index(op.f('certificates_issued_at_code_idx'), 'certificates', ['issued_at', 'code'], unique=False)
    op.add_column('users', sa.Column('token_version', sa.Integer(), server_default=sa.text('0'), nullable=False))
    op.add_column('users', sa.Column('admin_name', sa.Text(), server_default=sa.text("'Administrator'"), nullable=False))
    op.add_column('users', sa.Column('bio', sa.Text(), server_default=sa.text("''"), nullable=False))
    op.add_column('users', sa.Column('avatar', sa.Text(), server_default=sa.text("'initials'"), nullable=False))
    op.add_column('users', sa.Column('avatar_version', sa.Integer(), server_default=sa.text('0'), nullable=False))
    op.add_column('users', sa.Column('avatar_data', sa.LargeBinary(), nullable=True))
    op.create_check_constraint('profile', 'users',
                               "char_length(bio)<=280 AND char_length(admin_name) BETWEEN 2 AND 120")
    op.create_check_constraint('versions', 'users', "avatar_version >= 0 AND token_version >= 0")
    op.create_check_constraint('avatar', 'users',
        "avatar IN ('initials','fox','owl','frog','bear','cat','rabbit','custom') AND "
        "((avatar='custom' AND avatar_data IS NOT NULL AND octet_length(avatar_data) BETWEEN 1 AND 131072)"
        " OR (avatar<>'custom' AND avatar_data IS NULL))")


def downgrade() -> None:
    """Downgrade schema."""
    for name in ('profile', 'versions', 'avatar'):
        op.drop_constraint(op.f('users_' + name + '_check'), 'users', type_='check')
    op.drop_column('users', 'avatar_data')
    op.drop_column('users', 'avatar_version')
    op.drop_column('users', 'avatar')
    op.drop_column('users', 'bio')
    op.drop_column('users', 'admin_name')
    op.drop_column('users', 'token_version')
    op.drop_index(op.f('certificates_issued_at_code_idx'), table_name='certificates')
    op.drop_index(op.f('certificates_course_id_idx'), table_name='certificates')
    op.drop_table('certificates')
