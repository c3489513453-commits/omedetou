"""Per-owner material classification and reversible withdrawal from learning."""
from uuid import uuid4
from alembic import op
import sqlalchemy as sa

revision = '0017_textbook_materials'
down_revision = '0016_processing_auto_complete'
branch_labels = None
depends_on = None


def upgrade():
    table = op.create_table('textbook_materials',
        sa.Column('id', sa.String(32), primary_key=True),
        sa.Column('textbook_id', sa.String(32), sa.ForeignKey('textbooks.id'), nullable=False),
        sa.Column('source_file_id', sa.Integer(), sa.ForeignKey('source_files.id'), nullable=False),
        sa.Column('filename', sa.String(512), nullable=False),
        sa.Column('level', sa.String(2), nullable=True),
        sa.Column('level_managed', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.UniqueConstraint('textbook_id', 'source_file_id', name='uq_textbook_material_source'),
        sa.CheckConstraint("level IS NULL OR level IN ('N1','N2','N3','N4','N5')", name='ck_material_level'))
    op.create_index('ix_textbook_materials_textbook_id', 'textbook_materials', ['textbook_id'])
    op.create_index('ix_textbook_materials_source_file_id', 'textbook_materials', ['source_file_id'])
    connection = op.get_bind()
    rows = connection.execute(sa.text('SELECT j.textbook_id,j.source_file_id,j.document_title FROM processing_jobs j JOIN textbooks t ON t.id=j.textbook_id WHERE t.owner_user_id IS NOT NULL ORDER BY j.id')).mappings()
    seen = set()
    for row in rows:
        key = (row['textbook_id'], row['source_file_id'])
        if key in seen:
            continue
        seen.add(key)
        # Older personal uploads had no explicit per-material grade choice.
        connection.execute(table.insert().values(id=uuid4().hex, textbook_id=key[0], source_file_id=key[1],
            filename=row['document_title'], level=None, level_managed=True))


def downgrade():
    op.drop_table('textbook_materials')
