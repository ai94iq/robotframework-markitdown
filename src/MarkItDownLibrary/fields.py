"""Pure helpers that read a labelled field value out of Markdown."""

from MarkItDownLibrary.text import closest_line, excerpt


def field_value(
    markdown: str, label: str, separator: str = ":", next_line: bool = False, occurrence: int = 1,
) -> str:
    """Value of ``label``: table row first, then a "Label<sep> value" line, then (opt-in) the next line."""
    if occurrence < 1:
        raise ValueError(f"occurrence must be 1 or more, got {occurrence}")
    lines = markdown.splitlines()
    finders = [from_table, from_separator] + ([from_next_line] if next_line else [])
    for finder in finders:
        values = finder(lines, label, separator)
        if values:
            return nth_value(values, label, occurrence)
    near = excerpt(markdown, closest_line(markdown, label))
    raise AssertionError(f"Field '{label}' not found. Closest lines:\n{near}")


def nth_value(values: list[str], label: str, occurrence: int) -> str:
    if occurrence > len(values):
        raise AssertionError(f"Field '{label}' occurrence {occurrence} not found, {len(values)} found")
    return values[occurrence - 1]


def table_cells(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def from_table(lines: list[str], label: str, _separator: str) -> list[str]:
    rows = (table_cells(line) for line in lines)
    return [row[1] if len(row) > 1 else "" for row in rows if row and row[0] == label]


def from_separator(lines: list[str], label: str, separator: str) -> list[str]:
    prefix = label + separator
    stripped = (line.strip() for line in lines)
    return [text[len(prefix) :].strip() for text in stripped if text.startswith(prefix)]


def from_next_line(lines: list[str], label: str, separator: str) -> list[str]:
    texts = [line.strip() for line in lines if line.strip()] + [""]
    following = (texts[index + 1] for index, text in enumerate(texts) if text == label)
    return ["" if looks_like_label(value, separator) else value for value in following]


def looks_like_label(text: str, separator: str) -> bool:
    """An empty line or one ending in the separator reads as a label, not a value."""
    return not text or text.endswith(separator)
