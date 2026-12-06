from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

from MarkItDownLibrary.library import MarkItDownLibrary

DOC = "| Total Amount |  |\n\nCustomer: Ana Lima\n"


@pytest.fixture(scope="module")
def lib() -> MarkItDownLibrary:
    return MarkItDownLibrary()


def form_pdf(path: Path, value: str) -> Path:
    """A one-page PDF whose AcroForm has one text field, Total Amount."""
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    field = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
        NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("Total Amount"),
        NameObject("/V"): TextStringObject(value),
        NameObject("/Rect"): ArrayObject([NumberObject(10), NumberObject(10), NumberObject(100), NumberObject(30)]),
    })
    ref = writer._add_object(field)  # pyright: ignore[reportPrivateUsage]
    page[NameObject("/Annots")] = ArrayObject([ref])
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([ref])})  # pyright: ignore[reportPrivateUsage]
    writer.write(path)
    return path


# Field Should Be passes on the value and fails with the found value.
def test_field_should_be(lib: MarkItDownLibrary) -> None:
    lib.field_should_be(DOC, "Customer", "Ana Lima")
    with pytest.raises(AssertionError, match="'Customer' is 'Ana Lima', expected 'Bo'"):
        lib.field_should_be(DOC, "Customer", "Bo")


# Field Should Be Blank passes on a blank field and fails on a filled one.
def test_field_should_be_blank(lib: MarkItDownLibrary) -> None:
    lib.field_should_be_blank(DOC, "Total Amount")
    with pytest.raises(AssertionError, match="'Customer' is not blank"):
        lib.field_should_be_blank(DOC, "Customer")


# Get Field Value returns the value.
def test_get_field_value(lib: MarkItDownLibrary) -> None:
    assert lib.get_field_value(DOC, "Customer") == "Ana Lima"


# A PDF form field is read from the AcroForm.
def test_pdf_field_blank_acroform(lib: MarkItDownLibrary, tmp_path: Path) -> None:
    lib.pdf_field_should_be_blank(form_pdf(tmp_path / "blank.pdf", ""), "Total Amount")
    with pytest.raises(AssertionError, match="not blank"):
        lib.pdf_field_should_be_blank(form_pdf(tmp_path / "filled.pdf", "250"), "Total Amount")


def test_get_field_value_occurrence(lib: MarkItDownLibrary) -> None:
    """The keyword passes the occurrence on."""
    assert lib.get_field_value("Fee: 5\nFee: 7\n", "Fee", occurrence=2) == "7"


def test_field_should_be_blank_occurrence(lib: MarkItDownLibrary) -> None:
    """The second occurrence is the one checked."""
    lib.field_should_be_blank("Fee:\nFee: 7\n", "Fee")
    with pytest.raises(AssertionError, match="not blank"):
        lib.field_should_be_blank("Fee:\nFee: 7\n", "Fee", occurrence=2)


def test_field_should_be_occurrence(lib: MarkItDownLibrary) -> None:
    """The expected value is compared with the nth match."""
    lib.field_should_be("Fee: 5\nFee: 7\n", "Fee", "7", occurrence=2)
    with pytest.raises(AssertionError, match="is '5', expected '7'"):
        lib.field_should_be("Fee: 5\nFee: 7\n", "Fee", "7")


def test_long_found_value_is_cut_in_messages() -> None:
    """A long value is cut in the failure so the log stays short."""
    library = MarkItDownLibrary()
    with pytest.raises(AssertionError) as error:
        library.field_should_be_blank(f"Note: {'x' * 500}", "Note")
    assert len(str(error.value)) < 250


def test_keywords_take_ignore_case() -> None:
    """All three field keywords accept ignore_case."""
    library = MarkItDownLibrary()
    assert library.get_field_value("total: 5", "TOTAL", ignore_case=True) == "5"
    library.field_should_be("total: 5", "TOTAL", "5", ignore_case=True)
    library.field_should_be_blank("total:", "TOTAL", ignore_case=True)
