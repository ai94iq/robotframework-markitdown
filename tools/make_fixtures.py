"""Generate the atest fixtures from source, byte for byte the same on every run.

Run: .venv/Scripts/python.exe -I tools/make_fixtures.py
Uses only packages in requirements-dev.lock (openpyxl, python-pptx) and the
standard library. No DOCX writer is in the lock, so table.docx is built from
its WordprocessingML parts with zipfile.
"""

import zipfile
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches
from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject, TextStringObject,
)

FIXTURES = Path(__file__).resolve().parent.parent / "atest" / "fixtures"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)
FIXED_DATE = datetime(2026, 1, 1)

PAGE_HTML = """<!DOCTYPE html>
<html><head><title>Onboarding</title></head>
<body>
<h1>Onboarding Contract</h1>
<p>Customer: Ana Lima</p>
<p>Signed   by   the   branch office.</p>
<table>
<tr><th>Item</th><th>Amount</th></tr>
<tr><td>Setup</td><td>100</td></tr>
<tr><td>Total Amount</td><td></td></tr>
</table>
</body></html>
"""

DOCX_PARTS = {
    "[Content_Types].xml": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    ),
    "_rels/.rels": (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    ),
}


def docx_paragraph(text: str) -> str:
    return f"<w:p><w:r><w:t xml:space=\"preserve\">{text}</w:t></w:r></w:p>"


def docx_table(rows: list[list[str]]) -> str:
    cells = "".join(
        "<w:tr>" + "".join(f"<w:tc>{docx_paragraph(cell)}</w:tc>" for cell in row) + "</w:tr>" for row in rows
    )
    return f"<w:tbl>{cells}</w:tbl>"


def docx_document() -> str:
    body = (
        docx_paragraph("Order Summary")
        + docx_paragraph("Reference: ORD-7")
        + docx_table([["Product", "Qty", "Price"], ["Pen", "2", "3.50"], ["Paper", "", "9.00"]])
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )


def write_zip(target: Path, parts: dict[str, bytes]) -> None:
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in parts.items():
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)


def pin_zip_times(target: Path) -> None:
    """Rewrite an OOXML zip with fixed entry times so reruns give the same bytes."""
    with zipfile.ZipFile(target) as archive:
        parts = {info.filename: archive.read(info) for info in archive.infolist()}
    write_zip(target, parts)


def make_docx(target: Path) -> None:
    parts = {name: xml.encode() for name, xml in DOCX_PARTS.items()}
    parts["word/document.xml"] = docx_document().encode()
    write_zip(target, parts)


def make_xlsx(target: Path) -> None:
    workbook = Workbook()
    summary = workbook.active
    assert summary is not None
    summary.title = "Summary"
    summary.append(["Customer", "Total"])
    summary.append(["Ana", 0])
    summary.append(["Ben", None])
    items = workbook.create_sheet("Items")
    items.append(["Item", "Price"])
    items.append(["Pen", 3.5])
    workbook.properties.created = FIXED_DATE
    workbook.properties.modified = FIXED_DATE
    workbook.save(target)
    pin_zip_times(target)


def make_pptx(target: Path) -> None:
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    title = slide.shapes.title
    assert title is not None
    title.text = "Quarterly Review"
    shape = slide.shapes.add_table(3, 2, Inches(1), Inches(2), Inches(6), Inches(2))
    for row, values in enumerate([["Region", "Sales"], ["North", "120"], ["South", ""]]):
        for column, value in enumerate(values):
            shape.table.cell(row, column).text = value
    deck.core_properties.created = FIXED_DATE
    deck.core_properties.modified = FIXED_DATE
    deck.core_properties.last_modified_by = "fixtures"
    deck.save(str(target))
    pin_zip_times(target)


def pdf_with_text(text: str) -> PdfWriter:
    """A one-page PDF with one line of Helvetica text, as a contract would print it."""
    writer = PdfWriter()
    page = writer.add_blank_page(300, 200)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}  # pyright: ignore[reportPrivateUsage]
    )
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 20 150 Td ({text}) Tj ET".encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)  # pyright: ignore[reportPrivateUsage]
    return writer


def add_form_field(writer: PdfWriter, name: str, value: str) -> None:
    field = DictionaryObject({
        NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
        NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject(name),
        NameObject("/V"): TextStringObject(value),
        NameObject("/Rect"): ArrayObject([NumberObject(n) for n in (120, 140, 280, 160)]),
    })
    ref = writer._add_object(field)  # pyright: ignore[reportPrivateUsage]
    writer.pages[0][NameObject("/Annots")] = ArrayObject([ref])
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject({NameObject("/Fields"): ArrayObject([ref])})  # pyright: ignore[reportPrivateUsage]


def make_pdfs() -> None:
    """Contract PDFs: text only and with an AcroForm, each blank and filled."""
    for state, value in (("blank", ""), ("filled", "250")):
        pdf_with_text(f"Total Amount: {value}").write(FIXTURES / f"contract_text_{state}.pdf")
        form = pdf_with_text("Total Amount")
        add_form_field(form, "Total Amount", value)
        form.write(FIXTURES / f"contract_form_{state}.pdf")


def main() -> None:
    FIXTURES.mkdir(parents=True, exist_ok=True)
    (FIXTURES / "page.html").write_text(PAGE_HTML, encoding="utf-8", newline="\n")
    make_docx(FIXTURES / "table.docx")
    make_xlsx(FIXTURES / "invoice.xlsx")
    make_pptx(FIXTURES / "deck.pptx")
    make_pdfs()


if __name__ == "__main__":
    main()
