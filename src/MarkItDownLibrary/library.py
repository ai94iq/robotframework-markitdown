from io import BytesIO
from pathlib import Path

from markitdown import MarkItDown, StreamInfo
# Robot ships partial type hints for its decorators.
from robot.api.deco import keyword  # pyright: ignore[reportUnknownVariableType]

from MarkItDownLibrary.guard import check_size, checked_file
from MarkItDownLibrary.version import __version__

DEFAULT_MAX_BYTES = 50_000_000


class MarkItDownLibrary:
    """Converts local documents to Markdown with MarkItDown, offline.

    Only local files and in-memory bytes are converted; URLs and URI strings
    are refused, and plugins, LLM and Azure features stay off.
    """

    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LIBRARY_VERSION = __version__
    ROBOT_LIBRARY_DOC_FORMAT = "ROBOT"

    def __init__(self) -> None:
        self._keep_data_uris = False
        self._max_bytes = DEFAULT_MAX_BYTES
        # Plugins are third-party code, so only the built-in converters run.
        self._engine = MarkItDown(enable_plugins=False)

    @keyword
    def convert_file_to_markdown(self, path: Path | str, encoding: str | None = None) -> str:
        """Converts the local file ``path`` to Markdown and returns it."""
        source = checked_file(path, self._max_bytes)
        result = self._engine.convert_local(
            source, stream_info=StreamInfo(charset=encoding), keep_data_uris=self._keep_data_uris
        )
        return result.markdown

    @keyword
    def convert_bytes_to_markdown(self, data: bytes, extension: str, encoding: str | None = None) -> str:
        """Converts ``data`` to Markdown, using ``extension`` (for example ``.pdf``) as the format hint."""
        check_size(len(data), self._max_bytes)
        hint = StreamInfo(extension="." + extension.lstrip("."), charset=encoding)
        result = self._engine.convert_stream(BytesIO(data), stream_info=hint, keep_data_uris=self._keep_data_uris)
        return result.markdown

    @keyword
    def set_converter_options(self, keep_data_uris: bool = False, max_bytes: int = DEFAULT_MAX_BYTES) -> None:
        """Sets whether embedded data URIs stay in the output and the largest document size in bytes."""
        if max_bytes <= 0:
            raise ValueError(f"max_bytes must be positive, got {max_bytes}")
        self._keep_data_uris = keep_data_uris
        self._max_bytes = max_bytes
