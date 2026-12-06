import io
import zipfile
from pathlib import Path

import pytest

from MarkItDownLibrary.guard import check_document, checked_file


@pytest.mark.parametrize("path", ["\\\\host\\share\\a.pdf", "//host/share/a.pdf", "ftp://host/a.pdf", "s3://bucket/a.pdf"])
def test_network_paths_are_refused(path: str) -> None:
    with pytest.raises(ValueError, match="refused"):
        checked_file(path, 1000)


def test_nul_in_path_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="Cannot open"):
        checked_file("a\0b.pdf", 1000)


def test_local_file_passes(tmp_path: Path) -> None:
    target = tmp_path / "a.txt"
    target.write_text("x")
    assert checked_file(str(target), 1000) == target.resolve()


def zip_of(size: int) -> io.BytesIO:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", b"0" * size)
    buffer.seek(0)
    return buffer


def test_pdf_needs_its_header() -> None:
    check_document(io.BytesIO(b"%PDF-1.7 rest"), ".pdf", 1000)
    with pytest.raises(ValueError, match="not a PDF"):
        check_document(io.BytesIO(b"<html>error</html>"), ".PDF", 1000)


def test_office_file_needs_zip() -> None:
    check_document(zip_of(10), ".docx", 1000)
    with pytest.raises(ValueError, match="not a zip"):
        check_document(io.BytesIO(b"%PDF-1.7"), ".xlsx", 1000)


def test_zip_bomb_is_refused() -> None:
    with pytest.raises(ValueError, match="expands to"):
        check_document(zip_of(200_000), ".pptx", 1000)


def test_other_extension_is_not_checked() -> None:
    check_document(io.BytesIO(b"anything"), ".txt", 1000)


def test_stream_position_is_restored() -> None:
    stream = zip_of(10)
    check_document(stream, ".docx", 1000)
    assert stream.tell() == 0, "stream must be rewound"
