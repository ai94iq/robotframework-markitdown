import pytest

from MarkItDownLibrary.library import MarkItDownLibrary

from MarkItDownLibrary.tables import (
    blank_sheet_cells,
    sheet_cell,
    parse_tables,
    sheet_sections,
    split_row,
    table_as_dicts,
)

TWO_TABLES = """Intro

| Name | Total |
| --- | :---: |
| Ana |  |
| Ben | 5 |

Middle text

| Code |
| --- |
| X1 |
"""


# Two tables separated by text come back as two tables, header first.
def test_finds_two_tables() -> None:
    assert parse_tables(TWO_TABLES) == [
        [["Name", "Total"], ["Ana", ""], ["Ben", "5"]],
        [["Code"], ["X1"]],
    ]


# A blank cell stays an empty string.
def test_blank_cell_is_empty() -> None:
    assert split_row("| Ana |  |") == ["Ana", ""]


# An escaped pipe stays inside its cell as a plain pipe.
def test_escaped_pipe_stays() -> None:
    assert split_row(r"| a \| b | c |") == ["a | b", "c"]


# A short row is padded and a long row cut to the header width.
def test_ragged_rows_fit_header() -> None:
    markdown = "| A | B |\n| --- | --- |\n| 1 |\n| 1 | 2 | 3 |"
    assert parse_tables(markdown) == [[["A", "B"], ["1", ""], ["1", "2"]]]


# A table with only a header row has no body rows.
def test_header_only_table() -> None:
    markdown = "| A | B |\n|---|---|"
    assert parse_tables(markdown) == [[["A", "B"]]], "header row kept"
    assert table_as_dicts(parse_tables(markdown)[0]) == [], "no body rows"


# Pipe lines without a separator row are not a table.
def test_needs_separator_row() -> None:
    assert parse_tables("| A | B |\n| 1 | 2 |") == []


# Body rows are keyed by the header cells.
def test_rows_keyed_by_header() -> None:
    assert table_as_dicts([["Name", "Total"], ["Ana", ""]]) == [{"Name": "Ana", "Total": ""}]


# A blank header row (DOCX) gives way to the first body row.
def test_blank_header_promotes_row() -> None:
    table = [["", ""], ["Product", "Qty"], ["Pen", "2"]]
    assert table_as_dicts(table) == [{"Product": "Pen", "Qty": "2"}]


# A blank header with no body rows stays as it is.
def test_blank_header_alone_kept() -> None:
    assert table_as_dicts([["", ""]]) == []


# Each sheet heading maps to the Markdown under it.
def test_splits_sheet_sections() -> None:
    markdown = "## Summary\n| A |\n| --- |\n| 1 |\n\n## Items\n| B |\n| --- |\n| 2 |"
    sections = sheet_sections(markdown)
    assert list(sections) == ["Summary", "Items"], "sheet order kept"
    assert parse_tables(sections["Items"]) == [[["B"], ["2"]]], "Items table under its heading"


# Text before the first sheet heading belongs to no sheet.
def test_ignores_text_before_heading() -> None:
    assert sheet_sections("preamble\n## Only\nbody") == {"Only": "body"}


# The NaN pandas writes for an empty cell becomes an empty string.
def test_sheet_nan_becomes_blank() -> None:
    assert blank_sheet_cells([{"A": "NaN", "B": "NaNa"}]) == [{"A": "", "B": "NaNa"}]


# Whole-number floats lose the trailing .0; other numbers stay.
@pytest.mark.parametrize(
    ("raw", "expected"),
    [("0.0", "0"), ("12.0", "12"), ("-3.0", "-3"), ("3.5", "3.5"), ("10.05", "10.05"), ("1.0x", "1.0x")],
)
def test_sheet_whole_floats(raw: str, expected: str) -> None:
    assert sheet_cell(raw) == expected


def test_repeat_parse_returns_independent_copies() -> None:
    """The parse cache never hands out a list the caller can corrupt."""
    markdown = "| A |\n| --- |\n| 1 |\n"
    library = MarkItDownLibrary()
    library.get_tables_from_markdown(markdown)[0][1][0] = "changed"
    assert library.get_tables_from_markdown(markdown)[0][1][0] == "1"
