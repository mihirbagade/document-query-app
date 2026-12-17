"""Pull plain text out of uploaded files."""

import io
import zipfile
from dataclasses import dataclass
from pathlib import PurePath

import docx
from docx.table import Table
from pypdf import PdfReader

from app.exceptions import ExtractionError

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md")

# Small archives can unpack to something enormous, so check before parsing.
MAX_DOCX_UNPACKED_BYTES = 200 * 1024 * 1024


@dataclass(frozen=True)
class Page:
    text: str
    number: int | None = None  # Only PDFs have real page numbers.


def extract_pages(filename: str, data: bytes) -> list[Page]:
    extension = PurePath(filename).suffix.lower()
    try:
        if extension == ".pdf":
            pages = _read_pdf(data)
        elif extension == ".docx":
            pages = [Page(_read_docx(data))]
        else:
            pages = [Page(_read_text(data))]
    except ExtractionError:
        raise
    except Exception as exc:
        # The parsers raise all sorts of things when a file is corrupt.
        raise ExtractionError("This file is damaged or is not a valid document.") from exc

    pages = [page for page in pages if page.text.strip()]
    if not pages:
        raise ExtractionError("No text found. Scanned documents need OCR before uploading.")
    return pages


def _read_pdf(data: bytes) -> list[Page]:
    reader = PdfReader(io.BytesIO(data))
    # Files with only an owner password open with an empty one.
    if reader.is_encrypted and not reader.decrypt(""):
        raise ExtractionError("This PDF is password protected.")
    return [Page(page.extract_text(), number) for number, page in enumerate(reader.pages, 1)]


def _read_docx(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_DOCX_UNPACKED_BYTES:
            raise ExtractionError("This document is too large to read.")

    blocks: list[str] = []
    for block in docx.Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                blocks.append(" | ".join(cell.text.strip() for cell in row.cells))
        else:
            blocks.append(block.text)
    return "\n\n".join(blocks)


def _read_text(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")
