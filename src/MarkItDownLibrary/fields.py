"""Pure helpers that read a labelled field value out of Markdown."""

from MarkItDownLibrary.tables import split_row
from MarkItDownLibrary.text import closest_line, excerpt


def field_value(
    markdown: str, label: str, separator: str = ":", next_line: bool = False, occurrence: int = 1,
    ignore_case: bool = False,
) -> str:
    """Value of ``label``: table row first, then a "Label<sep> value" line, then (opt-in) the next line."""
    if occurrence < 1:
        raise ValueError(f"occurrence must be 1 or more, got {occurrence}")
    if not separator:
        raise ValueError("separator must not be empty")
    lines = markdown.splitlines()
    finders = [from_table, from_separator_or_next, from_next_line] if next_line else [from_table, from_separator]
    for finder in finders:
        values = finder(lines, label, separator, ignore_case)
        if values:
            return nth_value(values, label, occurrence)
    near = excerpt(markdown, closest_line(markdown, label))
    raise AssertionError(f"Field '{label}' not found. Closest lines:\n{near}")


def nth_value(values: list[str], label: str, occurrence: int) -> str:
    if occurrence > len(values):
        raise AssertionError(f"Field '{label}' occurrence {occurrence} not found, {len(values)} found")
    return values[occurrence - 1]


def same(text: str, label: str, ignore_case: bool) -> bool:
    return text.casefold() == label.casefold() if ignore_case else text == label


def starts(text: str, prefix: str, ignore_case: bool) -> bool:
    return text[: len(prefix)].casefold() == prefix.casefold() if ignore_case else text.startswith(prefix)


def table_cells(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return split_row(stripped)


def from_table(lines: list[str], label: str, _separator: str, ignore_case: bool) -> list[str]:
    rows = (table_cells(line) for line in lines)
    return [row[1] if len(row) > 1 else "" for row in rows if row and same(row[0], label, ignore_case)]


def from_separator(lines: list[str], label: str, separator: str, ignore_case: bool) -> list[str]:
    prefix = label + separator
    stripped = (line.strip() for line in lines)
    return [text[len(prefix) :].strip() for text in stripped if starts(text, prefix, ignore_case)]


def from_separator_or_next(lines: list[str], label: str, separator: str, ignore_case: bool) -> list[str]:
    """Like from_separator, but an empty remainder takes the next non-empty line unless it is another label."""
    prefix = label + separator
    values: list[str] = []
    for index, line in enumerate(lines):
        text = line.strip()
        if starts(text, prefix, ignore_case):
            values.append(text[len(prefix) :].strip() or following_value(lines[index + 1 :], separator))
    return values


def following_value(rest: list[str], separator: str) -> str:
    for line in rest:
        text = line.strip()
        if text:
            return "" if text.endswith(separator) else text
    return ""


def from_next_line(lines: list[str], label: str, separator: str, ignore_case: bool) -> list[str]:
    texts = [line.strip() for line in lines if line.strip()] + [""]
    following = (texts[index + 1] for index, text in enumerate(texts) if same(text, label, ignore_case))
    return ["" if looks_like_label(value, separator) else value for value in following]


def looks_like_label(text: str, separator: str) -> bool:
    """An empty line or one ending in the separator reads as a label, not a value."""
    return not text or text.endswith(separator)
