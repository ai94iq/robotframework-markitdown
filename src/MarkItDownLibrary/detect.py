"""Skips MarkItDown's content sniffing for formats the file extension already names."""

from collections.abc import Generator
from contextlib import contextmanager
from types import SimpleNamespace
from typing import Any, BinaryIO

TRUSTED_EXTENSIONS = frozenset({".pdf", ".docx", ".xlsx", ".pptx"})
_NO_GUESS = SimpleNamespace(status="skipped")


class SelectiveSniffer:
    """Stands in for MarkItDown's Magika detector; the real one runs unless trust is switched on."""

    def __init__(self, real: Any) -> None:
        self._real = real
        self._trust_extension = False

    def identify_stream(self, stream: BinaryIO) -> Any:
        if self._trust_extension:
            return _NO_GUESS
        return self._real.identify_stream(stream)

    @contextmanager
    def trusting(self, extension: str) -> Generator[None]:
        """Within the block, a trusted extension is taken as the format without sniffing the bytes."""
        self._trust_extension = extension.lower() in TRUSTED_EXTENSIONS
        try:
            yield
        finally:
            self._trust_extension = False
