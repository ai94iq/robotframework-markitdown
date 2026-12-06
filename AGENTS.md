# AGENTS.md

## What this is

robotframework-markitdown: a Robot Framework library (import name `MarkItDownLibrary`) that
converts local PDF, DOCX, XLSX, PPTX and HTML files to Markdown with MarkItDown, offline,
and checks their text, tables and field values. Python 3.10 to 3.14. Published on PyPI.
Design decisions are in `PLAN.md`; changes are in `CHANGELOG.md`.

## Setup

```sh
uv venv
uv pip install -e ".[acroform]" --group dev
```

Use the venv Python: `.venv/Scripts/python.exe` on Windows, `.venv/bin/python` elsewhere.

## Commands

```sh
python -m pytest
python -m robot -d <scratch dir> atest
python -m pyright
python -m robot.libdoc MarkItDownLibrary docs/MarkItDownLibrary.html
python -m build
```

- `pytest` runs `utest/`. `robot atest` runs `atest/`. Pyright runs strict on `src`, `utest`
  and `tools`.
- Run all three checks before any commit. Write robot output outside the repo.
- Rebuild the libdoc HTML when a keyword or its docs change.

## Layout

- `src/MarkItDownLibrary/library.py`: the keywords.
- `fields.py`, `tables.py`, `text.py`: pure parsers and matchers.
- `acroform.py`: optional PDF form reader (needs pypdf).
- `guard.py`: offline, size and file-type checks. `detect.py`: the extension shortcut that
  swaps MarkItDown's private sniffer; recheck it on every MarkItDown upgrade.
- `utest/`: pytest. `atest/`: Robot suites and fixtures. `tools/`: fixture generators.
- `docs/`: project site (`index.html`) and libdoc.

## Release

1. Bump `src/MarkItDownLibrary/version.py` and add a dated `CHANGELOG.md` section.
2. Rebuild the libdoc, run the three checks, commit.
3. Push `main`, tag `vX.Y.Z`, push the tag and create a GitHub release.
4. The release runs `.github/workflows/publish.yml`: tests on Python 3.10 to 3.14, then
   build and PyPI trusted publishing. Confirm the new version on PyPI.

GitHub CI runs on release only, so run the checks locally first.

## Rules

- No comments in code unless clean-code R25 allows it. No dates, names or history in
  docstrings.
- Plain ASCII in files. No emoji or arrows in Markdown.
- Write the failing test first. Keep pyright strict clean.
- Dependencies are exact pins. Vet a package before adding or changing one.
- Commit subject is `type: title`, 50 characters or fewer.
- Never push, tag or release without the owner's yes in the current session.
- Never commit local paths, tokens or `.claude/settings.local.json`.
