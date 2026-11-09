"""Separate reusable puzzle assets from monthly puzzle configuration."""

from alembic import op
import sqlalchemy as sa


revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "puzzle_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("original_filename", sa.String(512), nullable=False),
        sa.Column("relative_path", sa.String(1024), nullable=False, unique=True),
        sa.Column("image_format", sa.String(16), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    with op.batch_alter_table("puzzle_versions") as batch_op:
        batch_op.add_column(sa.Column("asset_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_puzzle_versions_asset_id_puzzle_assets",
            "puzzle_assets",
            ["asset_id"],
            ["id"],
        )
        batch_op.create_index("ix_puzzle_versions_asset_id", ["asset_id"])


def downgrade() -> None:
    with op.batch_alter_table("puzzle_versions") as batch_op:
        batch_op.drop_index("ix_puzzle_versions_asset_id")
        batch_op.drop_constraint(
            "fk_puzzle_versions_asset_id_puzzle_assets",
            type_="foreignkey",
        )
        batch_op.drop_column("asset_id")
    op.drop_table("puzzle_assets")
