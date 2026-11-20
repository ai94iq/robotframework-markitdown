import pytest

from MarkItDownLibrary.text import TextOptions, closest_line, excerpt, find_line, search_pattern

DOC = "# Title\n\nCustomer:   Ana  Lima\nSigned by the\nbranch office.\nTotal Amount: 5"
STRICT = TextOptions(ignore_case=False, normalize_whitespace=False)


# Spacing differences are ignored by default.
def test_normalizes_whitespace() -> None:
    assert find_line(DOC, "Customer: Ana Lima", TextOptions()) == 2


# A phrase that wraps across lines is found from its first line.
def test_finds_across_lines() -> None:
    assert find_line(DOC, "Signed by the branch office", TextOptions()) == 3


# Without normalising, spacing must match exactly.
def test_strict_spacing_misses() -> None:
    assert find_line(DOC, "Customer: Ana Lima", STRICT) is None


# Case is ignored only when asked.
@pytest.mark.parametrize(("ignore_case", "expected"), [(True, 5), (False, None)])
def test_case_option(ignore_case: bool, expected: int | None) -> None:
    assert find_line(DOC, "total amount", TextOptions(ignore_case=ignore_case)) == expected


# The closest line is the one most like the expected text.
def test_closest_line() -> None:
    assert closest_line(DOC, "Total Amont: 6") == 5


# The closest line of an empty document is line 0.
def test_closest_line_empty() -> None:
    assert closest_line("", "x") == 0


# The excerpt shows at most three numbered lines.
def test_excerpt_three_lines() -> None:
    assert excerpt(DOC, 3) == "  3: Customer:   Ana  Lima\n  4: Signed by the\n  5: branch office."


# The excerpt at the first line shows no line before it.
def test_excerpt_at_start() -> None:
    assert excerpt(DOC, 0) == "  1: # Title\n  2: "


# Long lines are cut in the excerpt.
def test_excerpt_cuts_long_lines() -> None:
    assert excerpt("x" * 200, 0) == "  1: " + "x" * 120 + "..."


# Patterns use multiline anchors.
def test_pattern_multiline() -> None:
    match = search_pattern(DOC, r"^Total Amount: (\d+)$")
    assert match is not None and match.group(1) == "5"
