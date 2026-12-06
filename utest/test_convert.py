import socket
from pathlib import Path

import pytest

from markitdown import ResourceLimitExceeded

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


CONTRACT_PDF = Path(__file__).parent.parent / "atest" / "fixtures" / "contract_text_filled.pdf"


def test_pdf_limit_stops_conversion(lib: MarkItDownLibrary) -> None:
    """A PDF over the total character limit is refused."""
    lib.set_pdf_limits(max_total_chars=5)
    with pytest.raises(ResourceLimitExceeded, match="total character limit"):
        lib.convert_file_to_markdown(CONTRACT_PDF)


def test_pdf_limit_applies_to_bytes(lib: MarkItDownLibrary) -> None:
    """The same limit holds for in-memory PDFs."""
    lib.set_pdf_limits(max_output_chars=5)
    with pytest.raises(ResourceLimitExceeded, match="output character limit"):
        lib.convert_bytes_to_markdown(CONTRACT_PDF.read_bytes(), ".pdf")


def test_default_pdf_limits_convert(lib: MarkItDownLibrary) -> None:
    """The defaults leave a normal PDF readable."""
    assert "Total Amount" in lib.convert_file_to_markdown(CONTRACT_PDF)


def test_pdf_limits_reset_by_new_call(lib: MarkItDownLibrary) -> None:
    """Calling the keyword again with defaults lifts an earlier limit."""
    lib.set_pdf_limits(max_total_chars=5)
    lib.set_pdf_limits()
    assert "Total Amount" in lib.convert_file_to_markdown(CONTRACT_PDF)


@pytest.mark.parametrize("name", ["max_chars_per_page", "max_total_chars", "max_output_chars"])
def test_pdf_limit_must_be_positive(lib: MarkItDownLibrary, name: str) -> None:
    """A zero limit names the option."""
    with pytest.raises(ValueError, match=name):
        lib.set_pdf_limits(**{name: 0})


def test_empty_extension_is_refused(lib: MarkItDownLibrary) -> None:
    with pytest.raises(ValueError, match="extension"):
        lib.convert_bytes_to_markdown(b"x", " . ")


def test_extension_case_and_space_are_normalised(lib: MarkItDownLibrary) -> None:
    assert "a" in lib.convert_bytes_to_markdown(b"a,b\n1,2\n", " .CSV ")


def test_pdf_extension_on_html_is_explained(lib: MarkItDownLibrary, tmp_path: Path) -> None:
    target = tmp_path / "report.pdf"
    target.write_text("<html><body>error</body></html>")
    with pytest.raises(ValueError, match="not a PDF"):
        lib.convert_file_to_markdown(target)


def test_sniffer_skips_for_pdf_only() -> None:
    """The real engine consults the detector for a .csv but not for a .pdf."""
    from MarkItDownLibrary.detect import SelectiveSniffer

    lib = MarkItDownLibrary()
    sniffer: SelectiveSniffer = lib._sniffer  # pyright: ignore[reportPrivateUsage]
    calls: list[int] = []
    real = sniffer._real  # pyright: ignore[reportPrivateUsage]

    class Spy:
        def identify_stream(self, stream: object) -> object:
            calls.append(1)
            return real.identify_stream(stream)

    sniffer._real = Spy()  # pyright: ignore[reportPrivateUsage]
    lib.convert_bytes_to_markdown(b"a,b\n1,2\n", ".csv")
    assert calls, "csv must be sniffed"
    calls.clear()
    lib.convert_file_to_markdown(FIXTURES.parent.parent / "atest" / "fixtures" / "contract_text_blank.pdf")
    assert not calls, "pdf must not be sniffed"


def test_raising_cap_raises_pdf_input_limit(lib: MarkItDownLibrary) -> None:
    """A cap above MarkItDown's own 128 MiB input limit lifts that limit too."""
    lib.set_converter_options(max_bytes=500_000_000)
    assert lib.effective_pdf_limits().max_input_bytes == 500_000_000


def test_default_cap_keeps_pdf_input_limit(lib: MarkItDownLibrary) -> None:
    """The default cap leaves MarkItDown's input limit alone."""
    assert lib.effective_pdf_limits().max_input_bytes == 134_217_728


def test_sheet_keywords_refuse_other_formats(lib: MarkItDownLibrary) -> None:
    """Only spreadsheets have sheets; an HTML page with h2 headings does not."""
    with pytest.raises(ValueError, match="not a spreadsheet"):
        lib.get_sheet_names(FIXTURES / "page.html")
