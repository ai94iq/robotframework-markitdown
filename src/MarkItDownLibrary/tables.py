"""Pure parsers for Markdown pipe tables and the sheet sections MarkItDown writes for XLSX."""

import re
from functools import lru_cache

Table = list[list[str]]

# A separator row: pipes around cells made only of dashes, with optional alignment colons.
SEPARATOR_CELL = re.compile(r"^:?-{3,}:?$")
SHEET_HEADING = re.compile(r"^## (?P<name>.+?)\s*$")
# pandas writes an empty spreadsheet cell as NaN.
SHEET_BLANK = "NaN"
# pandas writes a whole number in a float column as 12.0.
WHOLE_FLOAT = re.compile(r"^(?P<whole>-?\d+)\.0$")


def split_row(line: str) -> list[str]:
    """Split one pipe-table line into cells; a backslash-escaped pipe stays in its cell."""
    body = line.strip()
    body = body.removeprefix("|")
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    if "\\|" not in body:
        return [cell.strip() for cell in body.split("|")]
    cells: list[str] = []
    current: list[str] = []
    index = 0
    while index < len(body):
        char = body[index]
        if char == "\\" and body[index + 1 : index + 2] == "|":
            current.append("|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
        index += 1
    cells.append("".join(current).strip())
    return cells


def is_separator(line: str) -> bool:
    cells = split_row(line)
    return all(SEPARATOR_CELL.match(cell) for cell in cells)


def is_table_line(line: str) -> bool:
    return line.lstrip().startswith("|")


def fit_width(cells: list[str], width: int) -> list[str]:
    """Pad a short row with blank cells and cut a long one, so every row has the header width."""
    return (cells + [""] * width)[:width]


@lru_cache(maxsize=8)
def parse_tables(markdown: str) -> list[Table]:
    """Return every pipe table in ``markdown`` as rows of cells, header row first.

    The result is cached per document and shared, so callers must not change it.
    """
    return scan_tables(markdown)


def scan_tables(markdown: str) -> list[Table]:
    lines = markdown.splitlines()
    tables: list[Table] = []
    index = 0
    while index < len(lines) - 1:
        if is_table_line(lines[index]) and is_table_line(lines[index + 1]) and is_separator(lines[index + 1]):
            header = split_row(lines[index])
            rows = [header]
            index += 2
            while index < len(lines) and is_table_line(lines[index]):
                rows.append(fit_width(split_row(lines[index]), len(header)))
                index += 1
            tables.append(rows)
        else:
            index += 1
    return tables


def header_and_body(table: Table) -> tuple[list[str], Table]:
    """Split a table into header and body; an all-blank header (DOCX) yields to the first body row."""
    header, body = table[0], table[1:]
    if body and not any(header):
        return body[0], body[1:]
    return header, body


def table_as_dicts(table: Table) -> list[dict[str, str]]:
    """Return the body rows of ``table`` as dicts keyed by the header cells."""
    header, body = header_and_body(table)
    names = unique_names(header)
    return [dict(zip(names, row, strict=True)) for row in body]


def unique_names(header: list[str]) -> list[str]:
    """Repeated header names get _2, _3 and so on, so no column is lost."""
    seen: dict[str, int] = {}
    names: list[str] = []
    for name in header:
        seen[name] = seen.get(name, 0) + 1
        names.append(name if seen[name] == 1 else f"{name}_{seen[name]}")
    return names


def sheet_sections(markdown: str) -> dict[str, str]:
    """Map each ``## Sheet`` heading to the Markdown under it, in document order."""
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in markdown.splitlines():
        heading = SHEET_HEADING.match(line)
        if heading:
            current = sections.setdefault(heading.group("name"), [])
        elif current is not None:
            current.append(line)
    return {name: "\n".join(lines) for name, lines in sections.items()}


def sheet_cell(value: str) -> str:
    """Undo pandas cell text: NaN becomes an empty string and 12.0 becomes 12."""
    if value == SHEET_BLANK:
        return ""
    whole = WHOLE_FLOAT.match(value)
    return whole.group("whole") if whole else value


def blank_sheet_cells(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Apply sheet_cell to every cell of the rows."""
    return [{key: sheet_cell(value) for key, value in row.items()} for row in rows]
