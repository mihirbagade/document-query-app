"""Add user accounts, document owners and passage embeddings.

- users: new table.
- documents.owner_id: new nullable column. Existing documents keep NULL until the first
  account is created, which then claims them. No existing row is changed here.
- passage_embeddings: new table, one vector per passage, removed with its passage.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.add_column("documents", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.create_index("ix_documents_owner_id", "documents", ["owner_id"])
    op.create_foreign_key(
        "fk_documents_owner_id_users",
        "documents",
        "users",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.create_table(
        "passage_embeddings",
        sa.Column(
            "passage_id",
            sa.Integer(),
            sa.ForeignKey("passages.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("vector", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("passage_embeddings")
    op.drop_constraint("fk_documents_owner_id_users", "documents", type_="foreignkey")
    op.drop_index("ix_documents_owner_id", "documents")
    op.drop_column("documents", "owner_id")
    op.drop_table("users")
