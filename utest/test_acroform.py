from collections.abc import Callable
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, NumberObject, TextStringObject

from MarkItDownLibrary.acroform import acroform_fields
from MarkItDownLibrary.library import MarkItDownLibrary

RECT = ArrayObject([NumberObject(10), NumberObject(10), NumberObject(100), NumberObject(30)])


def widget(name: str, kind: str, value: str | None, parent: DictionaryObject | None = None) -> DictionaryObject:
    entries: dict[str, object] = {"/Type": NameObject("/Annot"), "/Subtype": NameObject("/Widget"), "/Rect": RECT}
    if name:
        entries["/T"] = TextStringObject(name)
    if kind:
        entries["/FT"] = NameObject(kind)
    if value is not None:
        entries["/V"] = NameObject(value) if kind == "/Btn" else TextStringObject(value)
    return DictionaryObject({NameObject(key): item for key, item in entries.items()})  # pyright: ignore[reportArgumentType]


Builder = Callable[[PdfWriter], list[object]]


def write_form(path: Path, build: Builder) -> Path:
    writer = PdfWriter()
    page = writer.add_blank_page(200, 200)
    refs = build(writer)
    page[NameObject("/Annots")] = ArrayObject(refs)  # pyright: ignore[reportArgumentType]
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject(refs)})  # pyright: ignore[reportPrivateUsage, reportArgumentType]
    writer.write(path)
    return path


def flat(*fields: DictionaryObject) -> Builder:
    def build(writer: PdfWriter) -> list[object]:
        return [writer._add_object(field) for field in fields]  # pyright: ignore[reportPrivateUsage, reportUnknownMemberType]

    return build


def test_unticked_checkbox_is_blank(tmp_path: Path) -> None:
    path = write_form(tmp_path / "a.pdf", flat(widget("Agree", "/Btn", "/Off"), widget("Paid", "/Btn", "/Yes")))
    assert acroform_fields(path) == {"Agree": "", "Paid": "/Yes"}


def test_missing_value_is_blank(tmp_path: Path) -> None:
    path = write_form(tmp_path / "a.pdf", flat(widget("Note", "/Tx", None)))
    assert acroform_fields(path) == {"Note": ""}


def test_whitespace_value_is_blank(tmp_path: Path) -> None:
    path = write_form(tmp_path / "a.pdf", flat(widget("Note", "/Tx", "  ")))
    assert acroform_fields(path) == {"Note": ""}


def test_zero_value_is_filled(tmp_path: Path) -> None:
    path = write_form(tmp_path / "a.pdf", flat(widget("Qty", "/Tx", "0")))
    assert acroform_fields(path) == {"Qty": "0"}


def test_nested_field_has_leaf_alias(tmp_path: Path) -> None:
    def build(writer: PdfWriter) -> list[object]:
        parent = DictionaryObject({NameObject("/T"): TextStringObject("form1")})
        parent_ref = writer._add_object(parent)  # pyright: ignore[reportPrivateUsage]
        child = widget("Total Amount", "/Tx", "250")
        child[NameObject("/Parent")] = parent_ref
        child_ref = writer._add_object(child)  # pyright: ignore[reportPrivateUsage]
        parent[NameObject("/Kids")] = ArrayObject([child_ref])
        return [parent_ref]

    fields = acroform_fields(write_form(tmp_path / "a.pdf", build))
    assert fields is not None
    assert fields["form1.Total Amount"] == "250", "qualified name"
    assert fields["Total Amount"] == "250", "leaf name"


def test_inherited_value_is_read(tmp_path: Path) -> None:
    def build(writer: PdfWriter) -> list[object]:
        parent = DictionaryObject({NameObject("/T"): TextStringObject("group"), NameObject("/FT"): NameObject("/Tx"),
                                   NameObject("/V"): TextStringObject("shared")})
        parent_ref = writer._add_object(parent)  # pyright: ignore[reportPrivateUsage]
        child = widget("part", "", None)
        child[NameObject("/Parent")] = parent_ref
        child_ref = writer._add_object(child)  # pyright: ignore[reportPrivateUsage]
        parent[NameObject("/Kids")] = ArrayObject([child_ref])
        return [parent_ref]

    fields = acroform_fields(write_form(tmp_path / "a.pdf", build))
    assert fields is not None and fields["group.part"] == "shared"


def test_ambiguous_leaf_has_no_alias(tmp_path: Path) -> None:
    def build(writer: PdfWriter) -> list[object]:
        refs: list[object] = []
        for group, value in (("a", "1"), ("b", "2")):
            parent = DictionaryObject({NameObject("/T"): TextStringObject(group)})
            parent_ref = writer._add_object(parent)  # pyright: ignore[reportPrivateUsage]
            child = widget("Fee", "/Tx", value)
            child[NameObject("/Parent")] = parent_ref
            parent[NameObject("/Kids")] = ArrayObject([writer._add_object(child)])  # pyright: ignore[reportPrivateUsage]
            refs.append(parent_ref)
        return refs

    fields = acroform_fields(write_form(tmp_path / "a.pdf", build))
    assert fields is not None
    assert "Fee" not in fields, "an ambiguous leaf name is not an alias"
    assert fields["a.Fee"] == "1" and fields["b.Fee"] == "2"


def test_pdf_without_form_gives_none(tmp_path: Path) -> None:
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.write(tmp_path / "plain.pdf")
    assert acroform_fields(tmp_path / "plain.pdf") is None


def test_corrupt_pdf_is_a_value_error(tmp_path: Path) -> None:
    target = tmp_path / "bad.pdf"
    target.write_bytes(b"%PDF-1.7\nnot really a pdf")
    with pytest.raises(ValueError, match="bad.pdf"):
        acroform_fields(target)


def test_encrypted_pdf_is_a_value_error(tmp_path: Path) -> None:
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.encrypt("secret")
    writer.write(tmp_path / "locked.pdf")
    with pytest.raises(ValueError, match="locked.pdf"):
        acroform_fields(tmp_path / "locked.pdf")


def test_unknown_label_warns_and_falls_back(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    path = write_form(tmp_path / "a.pdf", flat(widget("Total Amount", "/Tx", "250")))
    lib = MarkItDownLibrary()
    with pytest.raises(AssertionError, match="not found"):
        lib.pdf_field_should_be_blank(path, "Missing Label")
    assert "no field named 'Missing Label'" in caplog.text


FORM_BLANK = Path(__file__).parent.parent / "atest" / "fixtures" / "contract_form_blank.pdf"
FORM_FILLED = Path(__file__).parent.parent / "atest" / "fixtures" / "contract_form_filled.pdf"


def test_get_pdf_field_names_lists_fields() -> None:
    """The keyword lists the form's field names so a test can discover them."""
    assert "Total Amount" in MarkItDownLibrary().get_pdf_field_names(FORM_BLANK)


def test_get_pdf_field_value_reads_value() -> None:
    """The keyword returns the form value, blank as an empty string."""
    library = MarkItDownLibrary()
    assert library.get_pdf_field_value(FORM_FILLED, "Total Amount") == "250"
    assert library.get_pdf_field_value(FORM_BLANK, "Total Amount") == ""


def test_pdf_field_should_be_checks_value() -> None:
    """Pdf Field Should Be passes on the value and fails with the found one."""
    library = MarkItDownLibrary()
    library.pdf_field_should_be(FORM_FILLED, "Total Amount", "250")
    with pytest.raises(AssertionError, match="is '250', expected '99'"):
        library.pdf_field_should_be(FORM_FILLED, "Total Amount", "99")


def test_unknown_field_name_fails_with_names() -> None:
    """A name the form lacks fails and lists the names there are."""
    with pytest.raises(AssertionError, match="No form field 'Nope'.*Total Amount"):
        MarkItDownLibrary().get_pdf_field_value(FORM_BLANK, "Nope")


def test_pdf_without_form_fails_clearly(tmp_path: Path) -> None:
    """A PDF with no form has no field to read."""
    plain = tmp_path / "plain.pdf"
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.write(plain)
    with pytest.raises(AssertionError, match="has no form fields"):
        MarkItDownLibrary().get_pdf_field_names(plain)
