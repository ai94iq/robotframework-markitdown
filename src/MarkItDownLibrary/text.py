"""Pure helpers for text checks on Markdown: matching and short failure excerpts."""

import difflib
import re
from bisect import bisect_right
from dataclasses import dataclass

EXCERPT_RADIUS = 1
MAX_LINE_CHARS = 120


@dataclass(frozen=True, slots=True)
class TextOptions:
    ignore_case: bool = False
    normalize_whitespace: bool = True


@dataclass(frozen=True, slots=True)
class Haystack:
    """Markdown flattened for searching, with the start offset and source line of each piece."""

    text: str
    starts: list[int]
    line_numbers: list[int]

    def line_at(self, offset: int) -> int:
        return self.line_numbers[bisect_right(self.starts, offset) - 1]


def prepare(text: str, options: TextOptions) -> str:
    if options.normalize_whitespace:
        text = " ".join(text.split())
    return text.casefold() if options.ignore_case else text


def build_haystack(markdown: str, options: TextOptions) -> Haystack:
    joiner = " " if options.normalize_whitespace else "\n"
    pieces: list[str] = []
    starts: list[int] = []
    line_numbers: list[int] = []
    offset = 0
    for number, line in enumerate(markdown.splitlines()):
        piece = prepare(line, options)
        if options.normalize_whitespace and not piece:
            continue
        starts.append(offset)
        line_numbers.append(number)
        pieces.append(piece)
        offset += len(piece) + len(joiner)
    return Haystack(joiner.join(pieces), starts or [0], line_numbers or [0])


def find_line(markdown: str, expected: str, options: TextOptions) -> int | None:
    """Return the 0-based line where ``expected`` starts in ``markdown``, or None when it is absent."""
    haystack = build_haystack(markdown, options)
    offset = haystack.text.find(prepare(expected, options))
    return None if offset < 0 else haystack.line_at(offset)


def closest_line(markdown: str, expected: str) -> int:
    """Return the 0-based line most like the first line of ``expected`` (case and spacing ignored)."""
    target = " ".join(expected.split()).casefold()
    lines = markdown.splitlines()
    scores = [difflib.SequenceMatcher(None, target, " ".join(line.split()).casefold()).ratio() for line in lines]
    return max(range(len(lines)), key=scores.__getitem__, default=0)


def excerpt(markdown: str, line: int) -> str:
    """Return at most 3 numbered lines around ``line``, each cut to MAX_LINE_CHARS."""
    lines = markdown.splitlines()
    first = max(line - EXCERPT_RADIUS, 0)
    shown = lines[first : line + EXCERPT_RADIUS + 1]
    return "\n".join(f"  {first + index + 1}: {cut(text)}" for index, text in enumerate(shown))


def cut(line: str) -> str:
    return line if len(line) <= MAX_LINE_CHARS else line[:MAX_LINE_CHARS] + "..."


def search_pattern(markdown: str, pattern: str) -> re.Match[str] | None:
    return re.search(pattern, markdown, re.MULTILINE)
