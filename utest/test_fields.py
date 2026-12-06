import pytest

from MarkItDownLibrary.fields import field_value

DOC = """# Contract

| Item | Amount |
| --- | --- |
| Setup | 100 |
| Total Amount |  |

Customer: Ana Lima
Reference:
Signed By
Bo Chen
Due Date
Notes:
"""


# A table row whose first cell is the label gives the next cell.
def test_table_row_value() -> None:
    assert field_value(DOC, "Setup") == "100"


# A label found in a table with an empty next cell is blank.
def test_table_row_blank() -> None:
    assert field_value(DOC, "Total Amount") == ""


# A "Label: value" line gives the value.
def test_separator_line() -> None:
    assert field_value(DOC, "Customer") == "Ana Lima"


# A "Label:" line with nothing after it is blank.
def test_separator_line_blank() -> None:
    assert field_value(DOC, "Reference") == ""


# The next line is read only when asked.
def test_next_line_opt_in() -> None:
    assert field_value(DOC, "Signed By", next_line=True) == "Bo Chen"


# A next line that is itself a label is not a value.
def test_next_line_is_label() -> None:
    assert field_value(DOC, "Due Date", next_line=True) == ""


# A missing label fails with the label and a short excerpt.
def test_missing_label_fails() -> None:
    with pytest.raises(AssertionError, match="Field 'Total Amont' not found") as error:
        field_value(DOC, "Total Amont")
    assert str(error.value).count("\n") <= 3


# Without next_line, a bare label line is not found.
def test_bare_label_needs_next_line() -> None:
    with pytest.raises(AssertionError):
        field_value(DOC, "Signed By")


REPEATED = """| Fee | 10 |
| Fee | 20 |

Amount: 1
Amount: 2
Amount: 3
"""


def test_default_is_first_occurrence() -> None:
    """Without an occurrence the first match is returned."""
    assert field_value(REPEATED, "Amount") == "1"


def test_separator_second_occurrence() -> None:
    """Occurrence 2 returns the second labelled line."""
    assert field_value(REPEATED, "Amount", occurrence=2) == "2"


def test_table_second_occurrence() -> None:
    """Occurrence 2 returns the second table row with the label."""
    assert field_value(REPEATED, "Fee", occurrence=2) == "20"


def test_occurrence_past_last_fails() -> None:
    """An occurrence past the last match names the count found."""
    with pytest.raises(AssertionError, match="occurrence 4.*3 found"):
        field_value(REPEATED, "Amount", occurrence=4)


@pytest.mark.parametrize("occurrence", [0, -1])
def test_occurrence_below_one_fails(occurrence: int) -> None:
    """Occurrence counts from 1."""
    with pytest.raises(ValueError, match="occurrence must be 1 or more"):
        field_value(REPEATED, "Amount", occurrence=occurrence)
