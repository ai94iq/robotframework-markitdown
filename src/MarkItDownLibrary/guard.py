"""Input checks that run before any document reaches MarkItDown."""

from pathlib import Path

# Strings with these schemes would let MarkItDown fetch or read through a URI handler.
REFUSED_SCHEMES = ("file:", "http:", "https:", "data:")


def checked_file(path: Path | str, max_bytes: int) -> Path:
    """Return the resolved path of an existing regular file within the size cap."""
    if isinstance(path, str) and path.strip().lower().startswith(REFUSED_SCHEMES):
        raise ValueError(f"URI strings are refused, give a local file path: {path!r}")
    try:
        resolved = Path(path).resolve(strict=True)
    except (FileNotFoundError, NotADirectoryError):
        raise ValueError(f"File does not exist: {path}") from None
    if not resolved.is_file():
        raise ValueError(f"Path is not a regular file: {resolved}")
    check_size(resolved.stat().st_size, max_bytes)
    return resolved


def check_size(size: int, max_bytes: int) -> None:
    if size > max_bytes:
        raise ValueError(f"Document is {size} bytes, over the size cap of {max_bytes} bytes")
