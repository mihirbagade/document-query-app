from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    # MySQL DATETIME has no timezone, so everything is stored as naive UTC.
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


class DocumentStatus(StrEnum):
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    size_bytes: Mapped[int]
    status: Mapped[str] = mapped_column(String(20), default=DocumentStatus.PROCESSING)
    error: Mapped[str | None] = mapped_column(String(500))
    passage_count: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)


class Passage(Base):
    """A few consecutive sentences from a document. This is the unit we search."""

    __tablename__ = "passages"
    __table_args__ = (Index("ft_passages_content", "content", mysql_prefix="FULLTEXT"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    position: Mapped[int]
    page: Mapped[int | None]
    content: Mapped[str] = mapped_column(Text)
