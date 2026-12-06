"""Input checks that run before any document reaches MarkItDown."""

import re
import zipfile
from pathlib import Path
from typing import BinaryIO

from MarkItDownLibrary.detect import TRUSTED_EXTENSIONS

# Strings with these schemes would let MarkItDown fetch or read through a URI handler.
REFUSED_SCHEMES = ("file:", "http:", "https:", "data:")
URI_PREFIX = re.compile(r"^[a-z][a-z0-9+.-]+://", re.IGNORECASE)
NETWORK_PREFIXES = ("\\\\", "//")
PDF_HEADER = b"%PDF-"
EXPANSION_FACTOR = 10


def checked_file(path: Path | str, max_bytes: int) -> Path:
    """Return the resolved path of an existing local regular file within the size cap."""
    text = str(path)
    if isinstance(path, str) and (text.strip().lower().startswith(REFUSED_SCHEMES) or URI_PREFIX.match(text.strip())):
        raise ValueError(f"URI strings are refused, give a local file path: {path!r}")
    if text.startswith(NETWORK_PREFIXES):
        raise ValueError(f"Network paths are refused, copy the file locally: {path!r}")
    try:
        resolved = Path(path).resolve(strict=True)
    except (FileNotFoundError, NotADirectoryError):
        raise ValueError(f"File does not exist: {path}") from None
    except (OSError, RuntimeError, ValueError) as error:
        raise ValueError(f"Cannot open path {path!r}: {error}") from None
    if not resolved.is_file():
        raise ValueError(f"Path is not a regular file: {resolved}")
    check_size(resolved.stat().st_size, max_bytes)
    return resolved


def check_size(size: int, max_bytes: int) -> None:
    if size > max_bytes:
        raise ValueError(f"Document is {size} bytes, over the size cap of {max_bytes} bytes")


def check_document(stream: BinaryIO, extension: str, max_bytes: int) -> None:
    """For an extension taken on trust, fail early when the bytes are not that format or expand past the cap."""
    suffix = extension.lower()
    if suffix not in TRUSTED_EXTENSIONS:
        return
    start = stream.tell()
    try:
        if suffix == ".pdf":
            check_pdf_header(stream.read(1024), suffix)
        else:
            check_zip_expansion(stream, suffix, max_bytes)
    finally:
        stream.seek(start)


def check_pdf_header(head: bytes, suffix: str) -> None:
    if PDF_HEADER not in head:
        raise ValueError(f"The {suffix} document is not a PDF: no {PDF_HEADER.decode()} header found")


def check_zip_expansion(stream: BinaryIO, suffix: str, max_bytes: int) -> None:
    try:
        total = sum(item.file_size for item in zipfile.ZipFile(stream).infolist())
    except zipfile.BadZipFile:
        raise ValueError(f"The {suffix} document is not a zip package, so it is not an Office file") from None
    if total > max_bytes * EXPANSION_FACTOR:
        raise ValueError(f"The {suffix} document expands to {total} bytes, over {EXPANSION_FACTOR} times the size cap")
