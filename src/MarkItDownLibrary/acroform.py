"""Optional AcroForm reader; works only when the 'acroform' extra (pypdf) is installed."""

from pathlib import Path


def acroform_fields(path: Path) -> dict[str, str] | None:
    """Form field values by name, or None when pypdf is missing or the PDF has no form."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    fields = PdfReader(path).get_fields()
    if not fields:
        return None
    return {name: str(field.get("/V") or "") for name, field in fields.items()}
