"""Skips MarkItDown's content sniffing for formats the file extension already names."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from types import SimpleNamespace
from typing import Any, BinaryIO

TRUSTED_EXTENSIONS = frozenset({".pdf", ".docx", ".xlsx", ".pptx"})
_NO_GUESS = SimpleNamespace(status="skipped")
_TRUST_EXTENSION: ContextVar[bool] = ContextVar("trust_extension", default=False)


class SelectiveSniffer:
    """Stands in for MarkItDown's Magika detector; the real one runs unless trust is switched on."""

    def __init__(self, real: Any) -> None:
        self._real = real

    def identify_stream(self, stream: BinaryIO) -> Any:
        if _TRUST_EXTENSION.get():
            return _NO_GUESS
        return self._real.identify_stream(stream)

    @contextmanager
    def trusting(self, extension: str) -> Generator[None]:
        """Within the block, a trusted extension is taken as the format without sniffing the bytes."""
        token = _TRUST_EXTENSION.set(extension.lower() in TRUSTED_EXTENSIONS)
        try:
            yield
        finally:
            _TRUST_EXTENSION.reset(token)


def install_sniffer(engine: Any) -> SelectiveSniffer:
    """Replace the detector of a MarkItDown engine with a SelectiveSniffer and return it."""
    real = getattr(engine, "_magika", None)
    if real is None or not hasattr(real, "identify_stream"):
        raise RuntimeError("MarkItDown no longer exposes its content detector; the extension shortcut (PLAN D7) needs updating")
    sniffer = SelectiveSniffer(real)
    setattr(engine, "_magika", sniffer)
    return sniffer
