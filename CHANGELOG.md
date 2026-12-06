# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## 0.3.0 - 2026-12-06

### Changed

- `Field Should Be Blank` and `Field Should Be` take `occurrence`. All three
  field keywords take `ignore_case`; an empty `separator` is refused.
- Failure messages cut long found values at 120 characters.
- Table parsing is cached per document and about 3 times faster uncached; a
  repeated `Get Table Cell` on a 437 KB table went from 54 ms to 0.05 ms.
- A size cap above 128 MiB lifts MarkItDown's PDF input limit too.
- `Get Sheet Names` and `Get Sheet As Table` accept only `.xlsx` and `.xls`.
- Python 3.10 to 3.13 classifiers, and a test run on Python 3.10 to 3.14 in the
  release workflow before publishing.

### Added

- `Get Pdf Field Names`, `Get Pdf Field Value` and `Pdf Field Should Be`.
- With `next_line=True`, a `Label:` line with nothing after it takes the next
  non-empty line, so a value on the following line no longer reads as blank.
- `Pdf Field Should Be Blank` reads a checkbox that is off, a missing value and
  a value of spaces as blank, finds nested fields by qualified or leaf name,
  and warns when it falls back to the converted text. Encrypted or unreadable
  PDFs fail with a `ValueError`.
- Network paths, any `scheme://` string and Office files that expand past 10
  times the size cap are refused. A `.pdf`, `.docx`, `.xlsx` or `.pptx` whose
  bytes are not that format fails with a clear message.
- A table with repeated column names keeps every column, as `Name`, `Name_2`.
- `Convert Bytes To Markdown` trims and lower-cases the extension and refuses an
  empty one. The sniffing switch is per conversion context and fails with a
  clear message if MarkItDown drops its detector.
- The README dev setup installs the dev group, and README and the site state the
  URI, size and field rules.

## 0.2.2 - 2026-12-06

### Changed

- The README installs from PyPI and is shorter. The PyPI page shows it.
- `PLAN.md` records the sniffing shortcut and the Python 3.10 to 3.14 range.

## 0.2.1 - 2026-12-06

### Changed

- Conversion of `.pdf`, `.docx`, `.xlsx` and `.pptx` files trusts the file
  extension and skips MarkItDown's content sniffing. Small PDFs convert in
  about 2 ms instead of about 7 ms. A file with a wrong extension for these
  formats is no longer re-identified. This swaps a private MarkItDown
  attribute, so recheck it on each MarkItDown upgrade.

### Added

- README sections "Why use it" and "Measurements", and the project site in
  `docs/`.

## 0.2.0 - 2026-12-06

### Added

- `Set Pdf Limits`, which sets the PDF character limits of MarkItDown 0.1.10.
- `occurrence` argument of `Get Field Value`, for a label that repeats.

### Changed

- MarkItDown is pinned to 0.1.10 (was 0.1.9). Its PDF budgets now apply: a PDF
  over a limit fails with a resource limit error.
- The pinned dependencies are updated and re-vetted; see `PLAN.md` section 5.
- Development status is Alpha.

## 0.1.0 - 2026-11-20

### Added

- Convert keywords, `Convert File To Markdown` and `Convert Bytes To Markdown`,
  that run offline with a size cap.
- Text assertions: `Markdown Should Contain`, `Markdown Should Not Contain` and
  `Markdown Should Match Regexp`.
- Table keywords: `Get Tables From Markdown`, `Get Table From Markdown` and
  `Get Table Cell`.
- Sheet keywords for XLSX: `Get Sheet Names` and `Get Sheet As Table`.
- Field keywords: `Get Field Value`, `Field Should Be` and `Field Should Be Blank`,
  with an opt-in next-line rule.
- `Pdf Field Should Be Blank`, which reads AcroForm values through the optional
  pypdf reader (`acroform` extra) and falls back to the converted text.
- `Set Converter Options` for the size cap and data URI handling.
- Libdoc HTML keyword docs in `docs/`.
