from io import BytesIO
from pathlib import Path

from markitdown import MarkItDown, PdfLimits, StreamInfo
# Robot ships partial type hints for its decorators.
from robot.api.deco import keyword  # pyright: ignore[reportUnknownVariableType]

from MarkItDownLibrary.acroform import acroform_fields
from MarkItDownLibrary.detect import SelectiveSniffer
from MarkItDownLibrary.fields import field_value
from MarkItDownLibrary.guard import check_size, checked_file
from MarkItDownLibrary.tables import Table, blank_sheet_cells, header_and_body, parse_tables, sheet_sections, table_as_dicts
from MarkItDownLibrary.text import TextOptions, closest_line, excerpt, find_line, search_pattern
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
        self._pdf_limits = PdfLimits()
        # Plugins are third-party code, so only the built-in converters run.
        self._engine = MarkItDown(enable_plugins=False)
        # MarkItDown has no public switch to skip its content sniffing.
        self._sniffer = SelectiveSniffer(getattr(self._engine, "_magika"))
        setattr(self._engine, "_magika", self._sniffer)

    @keyword
    def convert_file_to_markdown(self, path: Path | str, encoding: str | None = None) -> str:
        """Converts the local file ``path`` to Markdown and returns it."""
        source = checked_file(path, self._max_bytes)
        with self._sniffer.trusting(source.suffix):
            result = self._engine.convert_local(
                source, stream_info=StreamInfo(charset=encoding), keep_data_uris=self._keep_data_uris,
                pdf_limits=self._pdf_limits,
            )
        return result.markdown

    @keyword
    def convert_bytes_to_markdown(self, data: bytes, extension: str, encoding: str | None = None) -> str:
        """Converts ``data`` to Markdown, using ``extension`` (for example ``.pdf``) as the format hint."""
        check_size(len(data), self._max_bytes)
        hint = StreamInfo(extension="." + extension.lstrip("."), charset=encoding)
        with self._sniffer.trusting(hint.extension or ""):
            result = self._engine.convert_stream(
                BytesIO(data), stream_info=hint, keep_data_uris=self._keep_data_uris, pdf_limits=self._pdf_limits
            )
        return result.markdown

    @keyword
    def set_converter_options(self, keep_data_uris: bool = False, max_bytes: int = DEFAULT_MAX_BYTES) -> None:
        """Sets whether embedded data URIs stay in the output and the largest document size in bytes."""
        if max_bytes <= 0:
            raise ValueError(f"max_bytes must be positive, got {max_bytes}")
        self._keep_data_uris = keep_data_uris
        self._max_bytes = max_bytes

    @keyword
    def set_pdf_limits(
        self, max_chars_per_page: int = 100_000, max_total_chars: int = 2_000_000, max_output_chars: int = 10_000_000,
    ) -> None:
        """Sets the PDF character limits; a PDF over a limit fails with a resource limit error.

        Each call replaces all three limits, so a call with no arguments restores the defaults.
        """
        self._pdf_limits = PdfLimits(
            max_input_bytes=self._pdf_limits.max_input_bytes,
            max_chars_per_page=max_chars_per_page,
            max_total_chars=max_total_chars,
            max_output_chars=max_output_chars,
        )

    @keyword
    def markdown_should_contain(
        self, markdown: str, expected: str, ignore_case: bool = False, normalize_whitespace: bool = True,
        msg: str | None = None,
    ) -> None:
        """Fails unless ``expected`` is in ``markdown``; the failure shows the 3 closest lines only."""
        if find_line(markdown, expected, TextOptions(ignore_case, normalize_whitespace)) is None:
            near = excerpt(markdown, closest_line(markdown, expected))
            raise AssertionError(msg or f"Markdown does not contain '{expected}'. Closest lines:\n{near}")

    @keyword
    def markdown_should_not_contain(
        self, markdown: str, expected: str, ignore_case: bool = False, normalize_whitespace: bool = True,
        msg: str | None = None,
    ) -> None:
        """Fails when ``expected`` is in ``markdown``; the failure shows the 3 lines where it was found."""
        line = find_line(markdown, expected, TextOptions(ignore_case, normalize_whitespace))
        if line is not None:
            raise AssertionError(msg or f"Markdown contains '{expected}'. Found at:\n{excerpt(markdown, line)}")

    @keyword
    def markdown_should_match_regexp(self, markdown: str, pattern: str, msg: str | None = None) -> str:
        """Fails unless ``pattern`` matches (multiline mode); returns the matched text."""
        match = search_pattern(markdown, pattern)
        if match is None:
            near = excerpt(markdown, closest_line(markdown, pattern))
            raise AssertionError(msg or f"Markdown does not match '{pattern}'. Closest lines:\n{near}")
        return match.group(0)

    @keyword
    def get_tables_from_markdown(self, markdown: str) -> list[Table]:
        """Returns every pipe table as rows of cells, header row first."""
        return parse_tables(markdown)

    @keyword
    def get_table_from_markdown(self, markdown: str, index: int = 0, header: str | None = None) -> list[dict[str, str]]:
        """Returns one table as rows keyed by header; ``header`` picks the first table with that column."""
        return table_as_dicts(pick_table(parse_tables(markdown), index, header))

    @keyword
    def get_table_cell(self, markdown: str, row: int, column: str | int, table: int = 0) -> str:
        """Returns the cell at body row ``row`` (0-based) and ``column`` (header name or 0-based number)."""
        header, body = header_and_body(pick_table(parse_tables(markdown), table, None))
        if not 0 <= row < len(body):
            raise AssertionError(f"Row {row} is out of range, the table has {len(body)} rows")
        return body[row][column_index(header, column)]

    @keyword
    def get_field_value(
        self, markdown: str, label: str, separator: str = ":", next_line: bool = False, occurrence: int = 1,
    ) -> str:
        """Returns the value of field ``label`` ('' when blank); a missing label fails.

        ``occurrence`` picks the nth match when the label repeats, counting from 1.
        """
        return field_value(markdown, label, separator, next_line, occurrence)

    @keyword
    def field_should_be_blank(self, markdown: str, label: str, separator: str = ":", next_line: bool = False) -> None:
        """Fails unless field ``label`` is found and blank."""
        check_blank(label, field_value(markdown, label, separator, next_line))

    @keyword
    def field_should_be(
        self, markdown: str, label: str, expected: str, separator: str = ":", next_line: bool = False,
    ) -> None:
        """Fails unless field ``label`` has the value ``expected``."""
        found = field_value(markdown, label, separator, next_line)
        if found != expected:
            raise AssertionError(f"Field '{label}' is '{found}', expected '{expected}'")

    @keyword
    def pdf_field_should_be_blank(self, path: Path | str, label: str) -> None:
        """Checks a PDF form field when pypdf and an AcroForm are there, else the converted text."""
        fields = acroform_fields(checked_file(path, self._max_bytes))
        if fields is not None and label in fields:
            check_blank(label, fields[label])
            return
        self.field_should_be_blank(self.convert_file_to_markdown(path), label)

    @keyword
    def get_sheet_names(self, path: Path | str) -> list[str]:
        """Returns the sheet names of an XLSX file in workbook order."""
        return list(sheet_sections(self.convert_file_to_markdown(path)))

    @keyword
    def get_sheet_as_table(self, path: Path | str, sheet: str) -> list[dict[str, str]]:
        """Returns one sheet as rows keyed by header; empty cells are blank and 12.0 reads as 12."""
        sections = sheet_sections(self.convert_file_to_markdown(path))
        if sheet not in sections:
            raise AssertionError(f"Sheet '{sheet}' not found, sheets are {list(sections)}")
        tables = parse_tables(sections[sheet])
        return blank_sheet_cells(table_as_dicts(tables[0])) if tables else []


def check_blank(label: str, found: str) -> None:
    if found:
        raise AssertionError(f"Field '{label}' is not blank, found '{found}'")


def pick_table(tables: list[Table], index: int, header: str | None) -> Table:
    """The first table with column ``header`` when given, else the table at ``index``."""
    if header is not None:
        for table in tables:
            if header in header_and_body(table)[0]:
                return table
        raise AssertionError(f"No table has a column named '{header}'")
    if not 0 <= index < len(tables):
        raise AssertionError(f"Table index {index} is out of range, the Markdown has {len(tables)} tables")
    return tables[index]


def column_index(header: list[str], column: str | int) -> int:
    """A header name wins; otherwise a number (Robot passes "1" as text) is a 0-based column."""
    if isinstance(column, str) and column in header:
        return header.index(column)
    if isinstance(column, int) or column.isdigit():
        number = int(column)
        if 0 <= number < len(header):
            return number
    raise AssertionError(f"Column '{column}' not found, columns are {header}")
