"""Pure helpers that read a labelled field value out of Markdown."""

from MarkItDownLibrary.text import closest_line, excerpt


def field_value(markdown: str, label: str, separator: str = ":", next_line: bool = False) -> str:
    """Value of ``label``: table row first, then a "Label<sep> value" line, then (opt-in) the next line."""
    lines = markdown.splitlines()
    for finder in (from_table, from_separator):
        value = finder(lines, label, separator)
        if value is not None:
            return value
    if next_line:
        value = from_next_line(lines, label, separator)
        if value is not None:
            return value
    raise AssertionError(f"Field '{label}' not found. Closest lines:\n{excerpt(markdown, closest_line(markdown, label))}")


def table_cells(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def from_table(lines: list[str], label: str, separator: str) -> str | None:
    for line in lines:
        cells = table_cells(line)
        if cells and cells[0] == label:
            return cells[1] if len(cells) > 1 else ""
    return None


def from_separator(lines: list[str], label: str, separator: str) -> str | None:
    prefix = label + separator
    for line in lines:
        stripped = line.strip()
        if stripped.startswith(prefix):
            return stripped[len(prefix) :].strip()
    return None


def from_next_line(lines: list[str], label: str, separator: str) -> str | None:
    texts = [line.strip() for line in lines if line.strip()]
    for index, text in enumerate(texts):
        if text == label:
            following = texts[index + 1] if index + 1 < len(texts) else ""
            return "" if looks_like_label(following, separator) else following
    return None


def looks_like_label(text: str, separator: str) -> bool:
    """An empty line or one ending in the separator reads as a label, not a value."""
    return not text or text.endswith(separator)
