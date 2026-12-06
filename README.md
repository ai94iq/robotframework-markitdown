# robotframework-markitdown

Robot Framework keywords that read PDF, DOCX, XLSX, PPTX and HTML files as
Markdown, then check their text, tables and field values. Conversion uses
Microsoft MarkItDown and runs offline.

Project site: <https://ai94iq.github.io/robotframework-markitdown/>

## Install

Requires Python 3.10 to 3.14. pip installs Robot Framework 7.5.1 and
MarkItDown 0.1.10. The package is not on PyPI yet; install it from GitHub:

```sh
pip install git+https://github.com/ai94iq/robotframework-markitdown@v0.2.1
```

For AcroForm (fillable PDF) field values, add the `acroform` extra, which
installs pypdf:

```sh
pip install "robotframework-markitdown[acroform] @ git+https://github.com/ai94iq/robotframework-markitdown@v0.2.1"
```

## Example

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
| Convert Bytes To Markdown | Converts bytes, such as a response body. |
| Markdown Should Contain | Passes when the text is in the Markdown. |
| Markdown Should Not Contain | Passes when the text is not in the Markdown. |
| Markdown Should Match Regexp | Passes when a multiline regexp matches. |
| Get Tables From Markdown | Returns every pipe table as rows of cells. |
| Get Table From Markdown | Returns one table as rows keyed by its header. |
| Get Table Cell | Returns one cell by row number and column. |
| Get Field Value | Returns a labelled field's value, or `""` when blank. |
| Field Should Be | Passes when a labelled field has the expected value. |
| Field Should Be Blank | Passes when a labelled field is found and empty. |
| Pdf Field Should Be Blank | Checks a PDF form field, or the text when there is none. |
| Get Sheet Names | Returns the XLSX sheet names in workbook order. |
| Get Sheet As Table | Returns one XLSX sheet as rows keyed by header. |
| Set Converter Options | Sets the size cap and whether data URIs are kept. |
| Set Pdf Limits | Sets the PDF character limits MarkItDown enforces. |

Full keyword docs:
[MarkItDownLibrary.html](https://github.com/ai94iq/robotframework-markitdown/blob/main/docs/MarkItDownLibrary.html)

## Offline and limits

- Only local files and bytes are converted. Paths starting with `file:`,
  `http:`, `https:` or `data:` are refused.
- Plugins, LLM and Azure features are off.
- The default size cap is 50 MB; `Set Converter Options` changes it.
- Embedded data URIs are dropped unless `keep_data_uris` is set.
- A PDF over a character limit fails with a resource limit error. Defaults:
  100,000 characters a page, 2,000,000 in total, 10,000,000 in the output.
  `Set Pdf Limits` changes them; a call with no arguments restores them.
- Images convert only when `exiftool` is on `PATH` or named in
  `EXIFTOOL_PATH`; otherwise they convert to an empty string.
- For `.pdf`, `.docx`, `.xlsx` and `.pptx` the library trusts the file
  extension and skips MarkItDown's content sniffing. A file with a wrong
  extension for these formats is not re-identified. This swaps a private
  MarkItDown attribute, so recheck it on each MarkItDown upgrade.

## Field lookup

`Get Field Value`, `Field Should Be` and `Field Should Be Blank` find a label in
this order:

1. A table row whose first cell is the label; the value is the second cell.
2. A line that starts with the label and the separator (`:` by default); the
   value is the text after it.
3. Only with `next_line=True`: a line that is the label alone; the value is the
   next non-empty line, or blank if that line ends with the separator or the
   label is last.

`occurrence` picks the nth match (from 1) when a label repeats; past the last
match it fails and names the count. A label that is not found fails and shows
the closest lines.

`Pdf Field Should Be Blank` first looks for an AcroForm field with that name
(needs pypdf). If found, its value is checked. Otherwise, or without pypdf, the
check runs on the converted text with the rules above.

## Measurements

Every number is from a run on 2026-12-06 (Windows, Python 3.13, MarkItDown
0.1.10, pypdf 7.2.0). The plain read is pypdf `extract_text` over all pages.
Medians of 30 runs for the fixtures and 3 for the IRS forms.

| Check | Plain read | This library |
|---|---|---|
| Blank or filled, 4 fixtures in `atest/fixtures` | 3 of 4 | 4 of 4 |
| `contract_form_filled.pdf` (field value 250) | reads blank | reads filled |
| Conversion time, one-line fixtures | 0.52-0.53 ms | 2.11-2.20 ms |
| Conversion time, IRS W-9 (6 pages) | 55 ms | 2861 ms |
| Conversion time, IRS W-4 (5 pages) | 148 ms | 6912 ms |

The measurements support one claim: when a value lives in a form field, the
plain read can say blank and the library reads the value. They do not show a
size win (the Markdown is 1 to 2 characters longer on the one-line files) or a
speed win (the library is about 4 times slower on small files and much slower
on forms). Tokens were not measured. Four fixtures and two forms are a small
sample, and the forms have no known values beyond the one the test wrote.

## Development

```sh
uv pip install -e .[acroform]
python -m pytest
robot atest
pyright
python -m robot.libdoc MarkItDownLibrary docs/MarkItDownLibrary.html
```

`pytest` runs `utest/`, `robot atest` runs `atest/`, `pyright` checks `src`,
`utest` and `tools` in strict mode, and the last command rebuilds `docs/`.

## License

MIT.
