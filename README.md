# robotframework-markitdown

Robot Framework keywords that read PDF, DOCX, XLSX, PPTX and HTML files as
Markdown, then check their text, tables and field values. Conversion uses
Microsoft MarkItDown and runs offline.

Project site: <https://ai94iq.github.io/robotframework-markitdown/>

## Install

Requires Python 3.10 to 3.14. pip installs Robot Framework 7.5.1 and
MarkItDown 0.1.10.

```sh
pip install robotframework-markitdown
```

For AcroForm (fillable PDF) field values, add the `acroform` extra, which
installs pypdf:

```sh
pip install "robotframework-markitdown[acroform]"
```

Package page: <https://pypi.org/project/robotframework-markitdown/>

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
| Get Pdf Field Names | Returns the names of a PDF's form fields. |
| Get Pdf Field Value | Returns one PDF form field's value. |
| Pdf Field Should Be | Passes when a PDF form field has the expected value. |
| Get Sheet Names | Returns the XLSX sheet names in workbook order. |
| Get Sheet As Table | Returns one XLSX sheet as rows keyed by header. |
| Set Converter Options | Sets the size cap and whether data URIs are kept. |
| Set Pdf Limits | Sets the PDF character limits MarkItDown enforces. |

Full keyword docs:
[MarkItDownLibrary.html](https://github.com/ai94iq/robotframework-markitdown/blob/main/docs/MarkItDownLibrary.html)

## Offline and limits

- Only local files and bytes are converted, through MarkItDown's file and
  stream entry points. String paths that are URIs (`file:`, `http:`, `https:`,
  `data:`, or any `scheme://`) and network paths (`\\host\share`, `//host`)
  are refused; any other path must be an existing regular file.
- Plugins, LLM and Azure features are off.
- The default size cap is 50,000,000 bytes; `Set Converter Options` changes it.
  Each call replaces both its settings. Office files (`.docx`, `.xlsx`,
  `.pptx`) that expand past 10 times the cap are refused. Other limits come
  from MarkItDown.
- Any other format that MarkItDown's built-in converters read also converts,
  such as `.csv`, `.txt` and `.zip`; the `Get Sheet` keywords accept only
  `.xlsx` and `.xls`. A cap above MarkItDown's own 128 MiB PDF input limit
  raises that limit too. XLSX cells that pandas writes as `NaN` or `12.0` are
  cleaned only by the `Get Sheet` keywords, not by the field keywords.
- Embedded data URIs are dropped unless `keep_data_uris` is set.
- A PDF over a character limit fails with a resource limit error. Defaults:
  100,000 characters a page, 2,000,000 in total, 10,000,000 in the output.
  `Set Pdf Limits` changes them; a call with no arguments restores them.
- Images convert only when `exiftool` is on `PATH` or named in
  `EXIFTOOL_PATH`; otherwise they convert to an empty string.
- For `.pdf`, `.docx`, `.xlsx` and `.pptx` the library trusts the file
  extension and skips MarkItDown's content sniffing. A file with a wrong
  extension for these formats fails with a message that it is not a PDF or
  not an Office file. This swaps a private MarkItDown attribute, so recheck it
  on each MarkItDown upgrade.

## Field lookup

`Get Field Value`, `Field Should Be` and `Field Should Be Blank` find a label in
this order:

1. A table row whose first cell is the label; the value is the second cell.
2. A line that starts with the label and the separator (`:` by default); the
   value is the text after it.
3. Only with `next_line=True`: a line that is the label alone; the value is the
   next non-empty line, or blank if that line ends with the separator or the
   label is last.

With `next_line=True`, `Label:` with nothing after it on its line also takes
the next non-empty line, unless that line ends with the separator.
Labels match exactly, including case, unless `ignore_case=True`. An empty
`separator` is refused. A value that ends with the separator reads as another
label in `next_line` mode. Failure messages cut long values at 120 characters.

`occurrence` picks the nth match (from 1) when a label repeats, on
`Get Field Value`, `Field Should Be` and `Field Should Be Blank`; matches are
counted within the first lookup step that finds any. Past the last match it
fails and names the count. A label that is not found fails and shows
the closest lines.

`Get Pdf Field Names`, `Get Pdf Field Value` and `Pdf Field Should Be` read the
form directly and need the `acroform` extra; a missing extra or a PDF without a
form fails with a message that says so.

`Pdf Field Should Be Blank` first looks for an AcroForm field with that name
(needs pypdf): the qualified name (`form1.Total`) or the leaf name when one
field has it. A checkbox or radio that is off, a missing value and a value of
spaces read as blank. If no field matches, or without pypdf, the check runs on
the converted text with the rules above and a warning says so; a text layer
can read blank where the form holds a value. An encrypted or unreadable PDF
fails with a `ValueError` naming the file.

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
uv pip install -e ".[acroform]" --group dev
python -m pytest
robot atest
pyright
python -m robot.libdoc MarkItDownLibrary docs/MarkItDownLibrary.html
```

The release workflow runs the tests on Python 3.10 to 3.14 before it publishes.
`pytest` runs `utest/`, `robot atest` runs `atest/`, `pyright` checks `src`,
`utest` and `tools` in strict mode, and the last command rebuilds `docs/`.

## License

MIT.
