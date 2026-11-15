# robotframework-markitdown: plan

Status: plan only, no library code yet. Date: 2026-11-15.

## 1. Goal

A Robot Framework library that turns files a test has downloaded or received
(PDF, DOCX, XLSX, PPTX, HTML, images) into Markdown with Microsoft MarkItDown,
then gives keywords to assert on that Markdown: text present, table cells,
labelled field values and blank fields.

Driving use case: an API or UI test downloads a contract PDF and checks that
its "Total Amount" field is blank.

## 2. Scope and non-goals

In scope:

- Local files and in-memory bytes (for example a RequestsLibrary response body).
- Formats: PDF, DOCX, XLSX, PPTX, HTML, CSV, plain text. Images only for
  metadata/EXIF text (no OCR, no LLM captions).
- Assertions on text, tables and "Label: value" style fields.
- Offline by default.

Non-goals:

- Visual or pixel comparison of documents (DocTest already does this).
- OCR of scanned PDFs or images.
- LLM image captioning, Azure Document Intelligence, Azure Content
  Understanding, audio or YouTube transcription.
- Fetching URLs (`convert_uri` / `convert_url`). Tests download the file with
  their own HTTP or Browser keywords first.
- PDF form (AcroForm) widget values. Text flattened by pdfminer is checked
  instead; see open decision D3.
- Editing or creating documents.

## 3. Keywords (proposed)

Library: `MarkItDownLibrary`, scope `GLOBAL` (stateless apart from config).
Static API with `@keyword` and type hints, so Robot converts arguments and
Libdoc shows types.

| Keyword | Signature | Returns |
|---|---|---|
| Convert File To Markdown | `path: Path, encoding: str = None` | `str` Markdown |
| Convert Bytes To Markdown | `data: bytes, extension: str, encoding: str = None` | `str` |
| Markdown Should Contain | `markdown: str, expected: str, ignore_case: bool = False, normalize_whitespace: bool = True, msg: str = None` | -- |
| Markdown Should Not Contain | same as above | -- |
| Markdown Should Match Regexp | `markdown: str, pattern: str, msg: str = None` | match |
| Get Tables From Markdown | `markdown: str` | `list[list[list[str]]]` |
| Get Table From Markdown | `markdown: str, index: int = 0, header: str = None` | `list[dict[str, str]]` rows keyed by header |
| Get Table Cell | `markdown: str, row: int, column: str or int, table: int = 0` | `str` |
| Get Field Value | `markdown: str, label: str, separator: str = ":", occurrence: int = 1` | `str` (empty string when blank) |
| Field Should Be Blank | `markdown: str, label: str, separator: str = ":"` | -- |
| Field Should Be | `markdown: str, label: str, expected: str, separator: str = ":"` | -- |
| Pdf Field Should Be Blank | `path: Path, label: str` | -- (convert + Field Should Be Blank) |
| Get Sheet Names | `path: Path` | `list[str]` (from the `## Sheet` headings MarkItDown emits for XLSX) |
| Get Sheet As Table | `path: Path, sheet: str` | `list[dict[str, str]]` |
| Set Converter Options | `keep_data_uris: bool = False, max_bytes: int = 50_000_000` | -- |

Get Field Value search order: a table row whose first cell is the label
(value = next cell), then a line `Label<sep> value`, then a line `Label`
followed by the next non-empty line only if that line is not itself a label
(opt-in, `next_line=True`). A label not found fails the test; found but empty
returns `""`. This rule is the part most likely to need tuning against real
documents (see D2).

Example:

```robotframework
*** Settings ***
Library    RequestsLibrary
Library    MarkItDownLibrary

*** Test Cases ***
New Contract Has No Total Amount
    ${resp}=    GET On Session    api    /contracts/${id}/pdf
    ${md}=      Convert Bytes To Markdown    ${resp.content}    .pdf
    Markdown Should Contain    ${md}    Onboarding Contract
    Field Should Be Blank      ${md}    Total Amount

Invoice Sheet Totals
    ${rows}=    Get Sheet As Table    ${OUTPUT DIR}/invoice.xlsx    Summary
    Should Be Equal    ${rows}[0][Total]    0
```

Failure messages show the label, what was found and the 3 lines around it,
never the whole document (documents can be large or hold personal data).

## 4. Offline and security stance

- Instantiate `MarkItDown(enable_plugins=False)` with no `llm_client`,
  no `docintel_endpoint` and no content-understanding settings. Never call
  `convert_uri`, `convert_url` or `convert` with a string that could be a URL;
  only `convert_local` and `convert_stream`.
- Reject paths that are not existing regular files; resolve the path and
  refuse `file:`/`http:`/`data:` strings.
- Size cap (default 50 MB) before conversion to avoid memory blowups.
- Install only the extras needed: `markitdown[pdf,docx,xlsx,pptx]`, never
  `[all]` (that pulls Azure SDKs, speech recognition and YouTube clients).
- The base package still depends on `requests` and `magika` (local file-type
  model, no network at runtime per its design; to verify in M1 with a
  network-blocked utest).
- Known issue reports: OX Security showed `convert_uri` with `file:` URIs reads
  local files through the MarkItDown MCP server; Microsoft called it by design.
  Third-party skill audits flag no SSRF policy or size limit in `convert_uri`.
  Old alpha 0.0.1a2-0.0.1a3 had a path traversal entry. Our design avoids
  every URI path, so these do not apply, but they set the rules above.
- Data URIs: `keep_data_uris=False` so embedded images do not bloat output.

## 5. Dependency vetting

Checked live on PyPI JSON API, 2026-11-15. Not installed.

| Package | Version | Publisher | License | Install scripts | Advisories | Network |
|---|---|---|---|---|---|---|
| markitdown | 0.1.9 (2026-10-21), Python >=3.10,<3.15 | Microsoft (Adam Fourney) | MIT | wheel available; sdist build backend to read in M0 | none found for 0.1.x; old alpha path traversal; MCP `file:` read report (by design) | only via convert_uri, LLM, Azure, YouTube features we do not use |
| pdfminer-six, pdfplumber | via [pdf] extra (>=20251230, >=0.11.9) | community | MIT | wheels | check in M0 | none |
| mammoth, lxml | via [docx] | community | BSD-2 / BSD-3 | wheels | check in M0 | none |
| openpyxl, pandas | via [xlsx] | community | MIT / BSD-3 | wheels | check in M0 | none |
| python-pptx | via [pptx] | community | MIT | wheels | check in M0 | none |
| magika | base, >=0.6.1,<2 | Google | Apache-2.0 | wheels with bundled model | check in M0 | none expected; verify |
| robotframework | latest 7.x, check at M0 | RF Foundation | Apache-2.0 | pure Python | check in M0 | none |

M0 completes the per-package advisory check (OSV / GitHub Advisory DB) and
pins exact versions in `pyproject.toml`.

## 6. Similar libraries: build or reuse

| Library | What it does | Gap for us |
|---|---|---|
| robotframework-doctestlibrary (DocTest) | Visual and text comparison of PDFs and images, `Get Text From Document`, PDF string checks; OCR via Tesseract; needs ImageMagick, Ghostscript, OpenCV | Heavy native deps; no DOCX/XLSX/PPTX; no table or field keywords |
| robotframework-pdf2textlibrary | PDF to text | PDF only, no tables or fields |

Decision proposed: build our own, small and offline. It adds DOCX, XLSX, PPTX
and HTML with one dependency, and table and field keywords that neither
library has. Use DocTest beside it when a visual check is needed.

## 7. Test strategy

- utest (pytest): field parser, table parser and Markdown helpers on plain
  string inputs, no MarkItDown needed. Each parser case includes a blank
  value, a missing label, a duplicate label and a label inside a table.
- utest with MarkItDown: convert each fixture and assert on stable snippets.
  One test runs with sockets blocked to prove no network.
- atest (Robot): one suite per format calling the public keywords, including
  failing-case tests checked with `Run Keyword And Expect Error`.
- Fixtures in `atest/fixtures/`, generated by a script in `tools/` from
  source (python-docx/openpyxl/reportlab-style or committed tiny files) so
  they are reproducible: contract.pdf (blank Total Amount), contract_filled.pdf,
  table.docx, invoice.xlsx (two sheets), deck.pptx, page.html, photo.jpg (EXIF).
  No real customer documents.
- Libdoc build in CI as a check that docs render.
- Coverage target for parsers: every branch.

## 8. Packaging

- Name `robotframework-markitdown`, import name `MarkItDownLibrary`
  (Robot naming convention `robotframework-<name>`).
- `pyproject.toml` with hatchling or setuptools, `requires-python >=3.10`,
  deps `robotframework>=7`, `markitdown[pdf,docx,xlsx,pptx]==<pinned>`.
- `src/MarkItDownLibrary/__init__.py` with `ROBOT_LIBRARY_SCOPE = "GLOBAL"`,
  `ROBOT_LIBRARY_VERSION`, `ROBOT_LIBRARY_DOC_FORMAT = "reST"` or `ROBOT`.
- Libdoc HTML in `docs/` generated by `python -m robot.libdoc`.
- Private repo until vetted; no PyPI publish without the owner.

## 9. Milestones

| M | Content | Done when |
|---|---|---|
| M0 | Pin versions, advisory check per package, read markitdown sdist build files | vetting table filled |
| M1 | Skeleton, convert keywords, offline guard, size cap | utest green incl. no-network test |
| M2 | Text and regexp assertions | atest green |
| M3 | Table keywords and sheet keywords | atest on DOCX/XLSX/HTML green |
| M4 | Field keywords incl. Pdf Field Should Be Blank | contract fixtures pass and fail as expected |
| M5 | Libdoc, README examples, first tag | docs build |

## 10. Open decisions

- D1 Library name: `MarkItDownLibrary` or `DocumentLibrary`.
- D2 Field rule: is "label on one line, value on next" on by default?
- D3 PDF form fields: add an optional AcroForm reader (pypdf) for
  fillable PDFs, or text only?
- D4 Formats: ship images (EXIF only) and PPTX in v1, or PDF/DOCX/XLSX/HTML first?
- D5 Publish to PyPI later, or keep private?

## 11. Sources

- MarkItDown PyPI: https://pypi.org/project/markitdown/ (JSON: https://pypi.org/pypi/markitdown/json)
- MarkItDown source: https://github.com/microsoft/markitdown
- OX Security report on MarkItDown MCP file read: https://www.ox.security/research-news/markitdown-mcp-exposes-developer-machines-to-file-theft/
- Aikido entry (alpha path traversal): https://intel.aikido.dev/cve/AIKIDO-2025-10088
- DocTest library: https://pypi.org/project/robotframework-doctestlibrary/
- Robot Framework User Guide, creating libraries: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#creating-test-libraries
