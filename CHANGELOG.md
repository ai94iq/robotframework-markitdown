# Changelog

All notable changes to this project are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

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
