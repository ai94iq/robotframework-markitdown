# robotframework-markitdown: plan

Status: M0 to M5 done 2026-11-20; 0.2.2 on markitdown 0.1.10 published to PyPI
2026-12-06 with trusted publishing. Plan date: 2026-11-15.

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
| Get Field Value | `markdown: str, label: str, separator: str = ":", next_line: bool = False, occurrence: int = 1` | `str` (empty string when blank) |
| Field Should Be Blank | `markdown: str, label: str, separator: str = ":", next_line: bool = False, occurrence: int = 1` | -- |
| Field Should Be | `markdown: str, label: str, expected: str, separator: str = ":", next_line: bool = False, occurrence: int = 1` | -- |
| Pdf Field Should Be Blank | `path: Path or str, label: str` | -- (AcroForm field first, else convert + Field Should Be Blank with a warning) |
| Get Sheet Names | `path: Path` | `list[str]` (from the `## Sheet` headings MarkItDown emits for XLSX) |
| Get Sheet As Table | `path: Path, sheet: str` | `list[dict[str, str]]` |
| Set Converter Options | `keep_data_uris: bool = False, max_bytes: int = 50_000_000` | -- |
| Set Pdf Limits | `max_chars_per_page: int = 100_000, max_total_chars: int = 2_000_000, max_output_chars: int = 10_000_000` | -- (MarkItDown 0.1.10 PDF budgets) |

Get Field Value `occurrence` picks the nth match of a repeated label.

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

Checked live 2026-11-20 (M0) and again 2026-12-06 for markitdown 0.1.10. Resolved with
`uv pip compile` for Python 3.14 (markitdown 0.1.10 allows >=3.10,<3.15). Every package below is its latest
stable on PyPI, not yanked, has no Inactive or Deprecated classifier, and has
no OSV advisory for the pinned version. Hashes are in `requirements-dev.lock`;
the venv installs wheels only (`--only-binary :all: --require-hashes`).

Sources: `https://pypi.org/pypi/<name>/json` (latest, yanked, classifiers,
license) and `https://api.osv.dev/v1/query` (package + version, ecosystem PyPI).

markitdown sdist build files (read before install,
https://files.pythonhosted.org/packages/f4/e3/035166ffa9b79c432693e3467f15a0208d863a4b74ca0ef7f40dfd9c5dcd/markitdown-0.1.9.tar.gz,
same files in 0.1.10):
backend `hatchling.build`, no setup.py, no custom build hooks; sdist holds only
`src/markitdown`. `[all]` adds Azure, speech and YouTube clients and is not used.

| Package | Pinned | Latest | License | OSV | Role | Verdict |
|---|---|---|---|---|---|---|
| beautifulsoup4 | 4.15.0 | 4.15.0 | MIT License | none | transitive | pass |
| certifi | 2026.11.20 | 2026.11.20 | MPL-2.0 | none | transitive | pass |
| cffi | 2.1.1 | 2.1.1 | MIT-0 | none | transitive | pass |
| charset-normalizer | 3.5.3 | 3.5.3 | MIT | none | transitive | pass |
| click | 8.5.1 | 8.5.1 | BSD-3-Clause | none | transitive | pass |
| cobble | 0.1.4 | 0.1.4 | -- | none | transitive | pass |
| colorama | 0.4.6 | 0.4.6 | -- | none | transitive | pass |
| cryptography | 51.0.1 | 51.0.1 | Apache-2.0 OR BSD-3-Clause | none | transitive | pass |
| defusedxml | 0.7.1 | 0.7.1 | PSFL | none | transitive | pass |
| et-xmlfile | 2.0.0 | 2.0.0 | MIT | none | transitive | pass |
| flatbuffers | 25.12.19 | 25.12.19 | Apache 2.0 | none | transitive | pass |
| hatchling | 1.33.0 | 1.33.0 | MIT | none | build backend | pass |
| idna | 3.21 | 3.21 | BSD-3-Clause | none | transitive | pass |
| iniconfig | 2.3.1 | 2.3.1 | MIT | none | transitive | pass |
| lxml | 6.2.1 | 6.2.1 | BSD-3-Clause | none | transitive | pass |
| magika | 1.0.3 | 1.0.3 | Apache-2.0 | none | transitive | pass |
| mammoth | 1.13.1 | 1.13.1 | BSD-2-Clause | none | transitive | pass |
| markdownify | 1.2.4 | 1.2.4 | -- | none | transitive | pass |
| markitdown | 0.1.10 | 0.1.10 | MIT | none | direct | pass |
| nodeenv | 1.12.0 | 1.12.0 | BSD | none | transitive | pass |
| numpy | 2.5.5 | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib A | none | transitive | pass |
| onnxruntime | 1.32.0 | 1.32.0 | MIT License | none | transitive | pass |
| openpyxl | 3.1.5 | 3.1.5 | MIT | none | transitive | pass |
| packaging | 26.4 | 26.4 | Apache-2.0 OR BSD-2-Clause | none | transitive | pass |
| pandas | 3.1.2 | 3.1.2 | BSD-3-Clause | none | transitive | pass |
| pdfminer-six | 20260107 | 20260107 | MIT | none | transitive | pass |
| pdfplumber | 0.11.11 | 0.11.11 | -- | none | transitive | pass |
| pillow | 13.0.0 | 13.0.0 | MIT-CMU | none | transitive | pass |
| pluggy | 1.7.0 | 1.7.0 | MIT | none | transitive | pass |
| protobuf | 7.36.2 | 7.36.2 | 3-Clause BSD License | none | transitive | pass |
| pycparser | 3.12 | 3.12 | BSD-3-Clause | none | transitive | pass |
| pygments | 2.21.0 | 2.21.0 | BSD-2-Clause | none | transitive | pass |
| pypdf | 7.2.0 | 7.2.0 | BSD-3-Clause | none | optional extra acroform | pass |
| pypdfium2 | 5.15.2 | 5.15.2 | BSD-3-Clause, Apache-2.0, dependency lic | none | transitive | pass |
| pyright | 1.1.414 | 1.1.414 | MIT | none | dev | pass |
| pytest | 9.2.0 | 9.2.0 | MIT | none | dev | pass |
| python-dateutil | 4.0.0 | 4.0.0 | BSD-3-Clause | none | transitive | pass |
| python-pptx | 1.0.2 | 1.0.2 | MIT | none | transitive | pass |
| requests | 2.34.2 | 2.34.2 | Apache-2.0 | none | transitive | pass |
| robotframework | 7.5.1 | 7.5.1 | Apache License 2.0 | none | direct | pass |
| soupsieve | 4.1.4 | 4.1.4 | MIT | none | transitive | pass |
| typing-extensions | 4.16.0 | 4.16.0 | PSF-2.0 | none | transitive | pass |
| tzdata | 2026.6 | 2026.6 | Apache-2.0 | none | transitive | pass |
| urllib3 | 2.8.0 | 2.8.0 | MIT | none | transitive | pass |
| xlsxwriter | 3.3.5 | 3.3.5 | BSD-2-Clause | none | transitive | pass |

Notes: pyright from PyPI is a wrapper that runs Node.js (nodeenv is in the
lock) and may fetch the pyright npm package on first run; it is a dev tool
only. magika loads a bundled onnx model; the no-network utest blocks sockets
during conversion and passes.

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
  deps `robotframework==7.5.1` (exact, tested), `markitdown[pdf,docx,xlsx,pptx]==<pinned>`.
- `src/MarkItDownLibrary/__init__.py` with `ROBOT_LIBRARY_SCOPE = "GLOBAL"`,
  `ROBOT_LIBRARY_VERSION`, `ROBOT_LIBRARY_DOC_FORMAT = "reST"` or `ROBOT`.
- Libdoc HTML in `docs/` generated by `python -m robot.libdoc`.
- Public repo; PyPI publish by release with the owner's yes.

## 9. Milestones

| M | Content | Done when |
|---|---|---|
| M0 | Pin versions, advisory check per package, read markitdown sdist build files | vetting table filled |
| M1 | Skeleton, convert keywords, offline guard, size cap | utest green incl. no-network test |
| M2 | Text and regexp assertions | atest green |
| M3 | Table keywords and sheet keywords | atest on DOCX/XLSX/HTML green |
| M4 | Field keywords incl. Pdf Field Should Be Blank | contract fixtures pass and fail as expected |
| M5 | Libdoc, README examples, first tag | docs build |

## 10. Decisions

- D1 Library name: decided `MarkItDownLibrary`.
- D2 Field rule: decided, "label on one line, value on next" is opt-in
  (`next_line=True`), off by default (M4).
- D3 PDF form fields: decided, optional AcroForm reader with pypdf in the
  `acroform` extra, not a hard dependency.
- D4 Formats: decided, all formats in section 2 ship in v1 (PDF, DOCX, XLSX,
  PPTX, HTML, CSV, text, images EXIF only). Image text comes from MarkItDown
  only when the `exiftool` program is found (PATH or `EXIFTOOL_PATH`); with
  none, an image converts to an empty string. With ExifTool 13.65 on
  `EXIFTOOL_PATH` a JPEG with EXIF converts to `ImageSize` and `Artist` lines
  (probed 2026-12-06). The library does not install ExifTool, so images carry
  no atest fixture.
- D6 MarkItDown 0.1.10 limits: decided, keep MarkItDown's default PDF and
  archive budgets, expose the three PDF character limits in `Set Pdf Limits`,
  and leave archive limits at their defaults (archives are outside section 2).
- D9 Input guard: decided, network paths (`\\host\share`, `//host`) and any
  `scheme://` string are refused like URIs; an Office zip that expands past 10
  times the size cap is refused, because the cap counts compressed bytes only.
  `exiftool` is the one subprocess the library can start (images, D4).
- D5 PyPI: decided, publish by GitHub release with a trusted publisher
  (`publish.yml`, environment `pypi`); no stored token. No publish without the
  owner.
- D7 Content sniffing: decided, for `.pdf`, `.docx`, `.xlsx` and `.pptx` the
  library trusts the extension and skips MarkItDown's Magika sniffing
  (`detect.py`), which cut a small PDF from about 7 ms to about 2 ms. Other
  extensions are still sniffed, so text charset detection is kept. The cost is
  that a file with a wrong extension for those formats is not re-identified;
  `guard.check_document` turns the common case into a clear error (a PDF
  without `%PDF-`, an Office file that is not a zip), and the swap uses the private `MarkItDown._magika` attribute, so recheck it
  on each MarkItDown upgrade.
- D8 Python range: decided, 3.10 to 3.14. A 3.15 install fails because
  `onnxruntime`, which Magika needs, ships no 3.15 wheels (checked 2026-12-06);
  widen the range only when that changes and the tests pass.

## 11. Sources

- MarkItDown PyPI: https://pypi.org/project/markitdown/ (JSON: https://pypi.org/pypi/markitdown/json)
- MarkItDown source: https://github.com/microsoft/markitdown
- OX Security report on MarkItDown MCP file read: https://www.ox.security/research-news/markitdown-mcp-exposes-developer-machines-to-file-theft/
- Aikido entry (alpha path traversal): https://intel.aikido.dev/cve/AIKIDO-2025-10088
- DocTest library: https://pypi.org/project/robotframework-doctestlibrary/
- Robot Framework User Guide, creating libraries: https://robotframework.org/robotframework/latest/RobotFrameworkUserGuide.html#creating-test-libraries
