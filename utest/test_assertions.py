from pathlib import Path

import pytest

from MarkItDownLibrary import MarkItDownLibrary

DOC = "# Title\n\nCustomer: Ana\nTotal Amount: 5\nNotes\nEnd"
TABLES = "| Name | Total |\n| --- | --- |\n| Ana |  |\n\n| Code |\n| --- |\n| X1 |"
XLSX = Path(__file__).resolve().parent.parent / "atest" / "fixtures" / "invoice.xlsx"


@pytest.fixture
def lib() -> MarkItDownLibrary:
    return MarkItDownLibrary()


# A missing phrase fails with the closest three lines only.
def test_contain_failure_excerpt(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError) as caught:
        lib.markdown_should_contain(DOC, "Total Amount: 6")
    assert str(caught.value) == (
        "Markdown does not contain 'Total Amount: 6'. Closest lines:\n"
        "  3: Customer: Ana\n  4: Total Amount: 5\n  5: Notes"
    )


# A custom message replaces the default one.
def test_contain_custom_message(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match="^no total$"):
        lib.markdown_should_contain(DOC, "nothing here", msg="no total")


# Present text passes, with case ignored when asked.
def test_contain_passes(lib: MarkItDownLibrary) -> None:
    lib.markdown_should_contain(DOC, "total amount:   5", ignore_case=True)


# A forbidden phrase fails and shows where it was found.
def test_not_contain_failure(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError) as caught:
        lib.markdown_should_not_contain(DOC, "Notes")
    assert str(caught.value) == "Markdown contains 'Notes'. Found at:\n  4: Total Amount: 5\n  5: Notes\n  6: End"


# Absent text passes the negative check.
def test_not_contain_passes(lib: MarkItDownLibrary) -> None:
    lib.markdown_should_not_contain(DOC, "Refund")


# A matching pattern returns the matched text.
def test_regexp_returns_match(lib: MarkItDownLibrary) -> None:
    assert lib.markdown_should_match_regexp(DOC, r"Total Amount: \d+") == "Total Amount: 5"


# A pattern with no match fails with the closest lines.
def test_regexp_failure(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match=r"^Markdown does not match '\^Refund\$'\. Closest lines:\n"):
        lib.markdown_should_match_regexp(DOC, "^Refund$")


# All tables come back as rows of cells.
def test_get_tables(lib: MarkItDownLibrary) -> None:
    assert lib.get_tables_from_markdown(TABLES) == [[["Name", "Total"], ["Ana", ""]], [["Code"], ["X1"]]]


# A table is picked by index or by a header it has.
@pytest.mark.parametrize(("index", "header", "expected"), [(1, None, [{"Code": "X1"}]), (0, "Code", [{"Code": "X1"}])])
def test_get_table(lib: MarkItDownLibrary, index: int, header: str | None, expected: list[dict[str, str]]) -> None:
    assert lib.get_table_from_markdown(TABLES, index, header) == expected


# A table index past the end fails with the table count.
def test_table_index_out_of_range(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match="^Table index 2 is out of range, the Markdown has 2 tables$"):
        lib.get_table_from_markdown(TABLES, 2)


# A header no table has fails with that header.
def test_table_header_missing(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match="^No table has a column named 'Price'$"):
        lib.get_table_from_markdown(TABLES, header="Price")


# A cell is found by column name or number.
@pytest.mark.parametrize("column", ["Total", 1])
def test_get_cell(lib: MarkItDownLibrary, column: str | int) -> None:
    assert lib.get_table_cell("| A | Total |\n| --- | --- |\n| x | 7 |", 0, column) == "7"


# A column name the table lacks fails with the columns it has.
def test_cell_missing_column(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match=r"^Column 'Qty' not found, columns are \['Name', 'Total'\]$"):
        lib.get_table_cell(TABLES, 0, "Qty")


# A row past the end fails with the row count.
def test_cell_missing_row(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match="^Row 3 is out of range, the table has 1 rows$"):
        lib.get_table_cell(TABLES, 3, "Name")


# Sheet names come from the workbook in order.
def test_sheet_names(lib: MarkItDownLibrary) -> None:
    assert lib.get_sheet_names(XLSX) == ["Summary", "Items"]


# A sheet comes back as rows with empty cells blank.
def test_sheet_as_table(lib: MarkItDownLibrary) -> None:
    assert lib.get_sheet_as_table(XLSX, "Summary") == [
        {"Customer": "Ana", "Total": "0"},
        {"Customer": "Ben", "Total": ""},
    ]


# A sheet name the workbook lacks fails with the names it has.
def test_sheet_missing(lib: MarkItDownLibrary) -> None:
    with pytest.raises(AssertionError, match=r"^Sheet 'Totals' not found, sheets are \['Summary', 'Items'\]$"):
        lib.get_sheet_as_table(XLSX, "Totals")
