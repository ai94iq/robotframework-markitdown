# robotframework-markitdown

Robot Framework keywords that read PDF, DOCX, XLSX, PPTX and HTML files as
Markdown, then check their text, tables and field values. Conversion uses
Microsoft MarkItDown and runs offline.

A test can download a contract PDF and check that its "Total Amount" field is
blank. It can also read a spreadsheet sheet as rows and check the totals.

The package is not on PyPI yet. Install it from GitHub, as shown below.

## Contents

- [Requirements](#requirements)
- [Install](#install)
- [Quick example](#quick-example)
- [Keywords](#keywords)
- [Offline and size limits](#offline-and-size-limits)
- [Field lookup](#field-lookup)
- [PDF form fields](#pdf-form-fields)
- [Why use it](#why-use-it)
- [Measurements](#measurements)
- [Development](#development)
- [License](#license)

## Requirements

- Python 3.10 to 3.14.
- Robot Framework 7.5.1 and MarkItDown 0.1.10. pip installs both.

## Install

```sh
pip install git+https://github.com/ai94iq/robotframework-markitdown@v0.2.0
```

For AcroForm (fillable PDF) field values, install the `acroform` extra. It adds
pypdf:

```sh
pip install "robotframework-markitdown[acroform] @ git+https://github.com/ai94iq/robotframework-markitdown@v0.2.0"
```

Import the library in a suite:

```robotframework
*** Settings ***
Library    MarkItDownLibrary
```

## Quick example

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

## Keywords

| Keyword | What it does |
|---|---|
| Convert File To Markdown | Converts a local file and returns the Markdown. |
| Convert Bytes To Markdown | Converts bytes, such as a response body, using an extension as the format hint. |
| Markdown Should Contain | Passes when the text is in the Markdown. Case and whitespace rules are options. |
| Markdown Should Not Contain | Passes when the text is not in the Markdown. |
| Markdown Should Match Regexp | Passes when a multiline regular expression matches. Returns the match. |
| Get Tables From Markdown | Returns every pipe table as rows of cells. |
| Get Table From Markdown | Returns one table as rows keyed by its header. |
| Get Table Cell | Returns one cell by body row number and column name or number. |
| Get Field Value | Returns the value of a labelled field. Returns an empty string when blank. |
| Field Should Be | Passes when a labelled field has the expected value. |
| Field Should Be Blank | Passes when a labelled field is found and empty. |
| Pdf Field Should Be Blank | Checks a PDF form field, or the converted text when there is no form field. |
| Get Sheet Names | Returns the sheet names of an XLSX file in workbook order. |
| Get Sheet As Table | Returns one XLSX sheet as rows keyed by header. |
| Set Converter Options | Sets the size cap and whether data URIs are kept. |
| Set Pdf Limits | Sets the PDF character limits that MarkItDown enforces. |

Full keyword docs:
[MarkItDownLibrary.html](https://github.com/ai94iq/robotframework-markitdown/blob/main/docs/MarkItDownLibrary.html)

## Offline and size limits

- Only local files and bytes are converted. A path that starts with `file:`,
  `http:`, `https:` or `data:` is refused.
- Plugins, LLM and Azure features are off. Only the built-in converters run.
- Each document is checked against a size cap before conversion. The default cap
  is 50 MB. `Set Converter Options` changes it.
- Embedded data URIs are dropped from the output unless `keep_data_uris` is set.
- A PDF over a character limit fails with a resource limit error. The defaults
  are 100,000 characters a page, 2,000,000 in total and 10,000,000 in the output.
  `Set Pdf Limits` changes them; a call with no arguments restores the defaults.
- Images convert to text only when the `exiftool` program is installed and on
  `PATH` (or named in `EXIFTOOL_PATH`). Without it an image converts to an empty
  string. The library does not install ExifTool.
- Unit tests block network calls while they convert files.

## Field lookup

`Get Field Value`, `Field Should Be` and `Field Should Be Blank` find a label in
this order:

1. A table row whose first cell is the label. The value is the second cell.
2. A line that starts with the label and the separator (`:` by default). The
   value is the text after the separator.
3. Only with `next_line=True`: a line that is the label alone. The value is the
   next non-empty line. If that line ends with the separator, or the label is
   the last line, the value is blank.

When a label repeats, `occurrence` picks the nth match (from 1) in the same
order of rules. An `occurrence` past the last match fails and names the count.

A label that is not found fails the test and shows the closest lines. A label
that is found with no value returns `""`.

## PDF form fields

`Pdf Field Should Be Blank` first looks for an AcroForm field with that name,
when pypdf is installed. If the field is there, its value is checked. Otherwise
the check runs on the converted text, with the field lookup rules above. Without
pypdf, the text check always runs.

## Why use it

- One import gives a test the file reading and the checks: convert a PDF,
  DOCX, XLSX, PPTX or HTML file, then check text, tables and labelled fields.
- `Pdf Field Should Be Blank` reads the AcroForm field value first. A plain
  text read of a filled form can miss that value (see the measurements).
- `Get Sheet As Table` returns an XLSX sheet as rows keyed by header.
- Failures show the closest lines, so a missing label is easy to find.
- Local files and bytes only; no network, plugin, LLM or Azure call.

## Measurements

Each number comes from a run on 2026-12-06 (Windows, Python 3.13, MarkItDown
0.1.10, pypdf 7.2.0). "Plain read" is pypdf `extract_text` over all pages.
Median of 30 runs per fixture; 3 for the two IRS forms.

| Check | Plain read | This library |
|---|---|---|
| Blank or filled, 4 fixtures in `atest/fixtures` | 3 of 4 | 4 of 4 |
| `contract_form_filled.pdf` (field value 250) | reads blank | reads filled |
| Conversion time, one-line fixtures | 0.52-0.53 ms | 2.11-2.20 ms |
| Conversion time, IRS W-9 (6 pages) | 55 ms | 2861 ms (4327 ms before the extension shortcut) |
| Conversion time, IRS W-4 (5 pages) | 148 ms | 6912 ms (7942 ms before) |

What this supports: on a form whose value lives in a field, the plain read
says blank and the library reads the value.

What it does not show:

- No size win. On the one-line fixtures the Markdown is 1 to 2 characters
  longer than the plain text.
- No speed win. The library is about 4 times slower per small file and much
  slower on larger forms. Tokens and model calls were not measured, and the two forms have no
  known field values beyond the ones the test wrote.
- Four fixtures and two public forms are a small sample.

For `.pdf`, `.docx`, `.xlsx` and `.pptx` files the library trusts the file
extension and skips MarkItDown's content sniffing. A file with a wrong
extension for these formats is not re-identified. Other extensions are still
sniffed. This relies on a private MarkItDown attribute, so it is re-checked on
each MarkItDown upgrade.

## Development

```sh
uv pip install -e .[acroform]
python -m pytest
robot atest
pyright
python -m robot.libdoc MarkItDownLibrary docs/MarkItDownLibrary.html
```

- `pytest` runs the unit tests in `utest/`.
- `robot atest` runs the acceptance suites in `atest/`.
- `pyright` checks `src`, `utest` and `tools` in strict mode.
- The last command rebuilds the keyword docs in `docs/`.

## License

MIT.
