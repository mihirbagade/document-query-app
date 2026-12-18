"""Initial schema: documents and passages.

Databases created before Alembic already have these tables, so this migration only
creates what is missing. It never changes or deletes existing tables.

Revision ID: 0001
Revises:
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())

    if "documents" not in existing:
        op.create_table(
            "documents",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("filename", sa.String(255), nullable=False),
            sa.Column("size_bytes", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False),
            sa.Column("error", sa.String(500)),
            sa.Column("passage_count", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if "passages" not in existing:
        op.create_table(
            "passages",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column(
                "document_id",
                sa.Integer(),
                sa.ForeignKey("documents.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("position", sa.Integer(), nullable=False),
            sa.Column("page", sa.Integer()),
            sa.Column("content", sa.Text(), nullable=False),
        )
        op.create_index("ix_passages_document_id", "passages", ["document_id"])
        op.create_index("ft_passages_content", "passages", ["content"], mysql_prefix="FULLTEXT")


def downgrade() -> None:
    # Dropping these would delete every document, so it has to be done by hand.
    raise NotImplementedError("The initial schema cannot be downgraded automatically.")
