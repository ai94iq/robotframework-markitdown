import socket
from pathlib import Path

import pytest

from MarkItDownLibrary import MarkItDownLibrary

FIXTURES = Path(__file__).parent / "fixtures"
PAGE = FIXTURES / "page.html"


@pytest.fixture
def lib() -> MarkItDownLibrary:
    return MarkItDownLibrary()


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)


@pytest.mark.parametrize(
    "source",
    ["file:///etc/passwd", "http://example.com/a.pdf", "HTTPS://example.com/a.pdf", "data:text/plain,hi"],
)
def test_rejects_uri_strings(lib: MarkItDownLibrary, source: str) -> None:
    with pytest.raises(ValueError, match="URI"):
        lib.convert_file_to_markdown(source)


def test_rejects_missing_file(lib: MarkItDownLibrary, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="does not exist"):
        lib.convert_file_to_markdown(tmp_path / "absent.pdf")


def test_rejects_directory(lib: MarkItDownLibrary, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a regular file"):
        lib.convert_file_to_markdown(tmp_path)


def test_rejects_file_over_cap(lib: MarkItDownLibrary) -> None:
    lib.set_converter_options(max_bytes=10)
    with pytest.raises(ValueError, match="size cap"):
        lib.convert_file_to_markdown(PAGE)


def test_rejects_bytes_over_cap(lib: MarkItDownLibrary) -> None:
    lib.set_converter_options(max_bytes=3)
    with pytest.raises(ValueError, match="size cap"):
        lib.convert_bytes_to_markdown(b"abcd", ".txt")


def test_rejects_non_positive_cap(lib: MarkItDownLibrary) -> None:
    with pytest.raises(ValueError, match="max_bytes"):
        lib.set_converter_options(max_bytes=0)


@pytest.mark.usefixtures("no_network")
def test_converts_file_offline(lib: MarkItDownLibrary) -> None:
    markdown = lib.convert_file_to_markdown(PAGE)
    assert "# Onboarding Contract" in markdown
    assert "| Total Amount |" in markdown
    assert "iVBORw0KGgo" not in markdown


@pytest.mark.usefixtures("no_network")
def test_converts_bytes_offline(lib: MarkItDownLibrary) -> None:
    markdown = lib.convert_bytes_to_markdown(b"name,total\nAna,\n", "csv")
    assert "| name | total |" in markdown


def test_keeps_data_uris_when_asked(lib: MarkItDownLibrary) -> None:
    lib.set_converter_options(keep_data_uris=True)
    assert "data:image/png;base64,iVBORw0KGgo" in lib.convert_file_to_markdown(PAGE)
