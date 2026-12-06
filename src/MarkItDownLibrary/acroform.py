"""Optional AcroForm reader; works only when the 'acroform' extra (pypdf) is installed."""

from pathlib import Path
from typing import Any

MAX_PARENT_DEPTH = 20


def acroform_fields(path: Path) -> dict[str, str] | None:
    """Form field values by qualified and leaf name, or None when pypdf is missing or the PDF has no form.

    A leaf name shared by two fields is left out; use the qualified name then.
    """
    form = read_form(path)
    return None if form is None else form[1]


def read_form(path: Path) -> tuple[list[str], dict[str, str]] | None:
    """The qualified field names and the values by name, or None when pypdf is missing or there is no form."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        return None
    try:
        fields = PdfReader(path).get_fields()
    except PyPdfError as error:
        raise ValueError(f"Cannot read the form fields of {path.name}: {error}") from error
    if not fields:
        return None
    values = {name: field_text(field) for name, field in fields.items()}
    return list(fields), {**leaf_aliases(fields, values), **values}


def required_form(path: Path) -> tuple[list[str], dict[str, str]]:
    """Like read_form, but a missing pypdf or a PDF without a form is an error that says so."""
    try:
        import pypdf  # noqa: F401  # pyright: ignore[reportUnusedImport]
    except ImportError as error:
        raise RuntimeError('Reading form fields needs pypdf: pip install "robotframework-markitdown[acroform]"') from error
    form = read_form(path)
    if form is None:
        raise AssertionError(f"{path.name} has no form fields")
    return form


def leaf_aliases(fields: dict[str, Any], values: dict[str, str]) -> dict[str, str]:
    leaves: dict[str, list[str]] = {}
    for name, field in fields.items():
        leaf = str(field.get("/T", name))
        leaves.setdefault(leaf, []).append(name)
    return {leaf: values[names[0]] for leaf, names in leaves.items() if len(names) == 1 and leaf not in values}


def inherited(field: Any, key: str) -> Any:
    """The value of ``key`` on the field or the nearest parent that has it."""
    node = field
    for _ in range(MAX_PARENT_DEPTH):
        if node is None:
            return None
        if key in node:
            return node[key]
        node = node["/Parent"].get_object() if "/Parent" in node else None
    return None


def field_text(field: Any) -> str:
    value = inherited(field, "/V")
    if value is None:
        return ""
    if inherited(field, "/FT") == "/Btn" and str(value) == "/Off":
        return ""
    if isinstance(value, list):
        return ", ".join(str(item).strip() for item in value).strip()  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    return str(value).strip()
