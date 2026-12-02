# Experiment Reporting

An Agent Skill for turning completed experiments into concise, high-signal handoffs—either plain Markdown when text and tables suffice, or clean desktop static HTML when visual comparison, batch browsing, or structured walkthroughs help. Reports use the user's language, keep one copy of each artifact, and use a single restrained light desktop style.

## Contents

- `SKILL.md` — editorial principles, format selection, and desktop presentation workflow.
- `assets/report.css` — standalone light desktop stylesheet covering comparison rows/matrices, atlas modal grids, sidebar page decks, and Git-style diffs.
- `assets/report.js` — optional zero-dependency interaction helpers (`data-sync-row`, `data-tabs`, `data-deck`, `data-col-group`, `data-atlas`).
- `assets/report-template.html` — default comparison starter.
- `assets/templates/atlas.html` — card-grid + `<dialog>` detail modal starter.
- `assets/templates/deck.html` — narrow left-sidebar discrete page-switching starter.
- `scripts/check_report.py` — Python 3 standard-library checker for local links, anchors, duplicate IDs, leftover placeholders, root-escaping paths, and clutter warnings.
- `scripts/render_diff.py` — Git-style unified HTML diff snippet generator (with inline word/CJK highlights) matching `assets/report.css`.
- `scripts/inline_report.py` — single-file offline HTML exporter with global SHA-256 asset deduplication and `--dry-run` size estimation.

## Use

Load `SKILL.md` through an Agent Skills-compatible tool:

```text
/skill:experiment-reporting Prepare a report for <experiment-directory>
```

Common script commands:

```bash
# Static check (links, anchors, placeholders, path portability, clutter warnings)
python3 scripts/check_report.py /path/to/experiment/index.html

# Generate a Git-style HTML diff snippet for prompts/texts
python3 scripts/render_diff.py before.txt after.txt --old-label "Before" --new-label "After"

# Estimate size and export a deduplicated single-file offline HTML
python3 scripts/inline_report.py /path/to/experiment/index.html --dry-run
python3 scripts/inline_report.py /path/to/experiment/index.html -o /path/to/report.inline.html
```

## Maintenance

This directory is an independent Git repository. Keep instructions, styles, templates, and scripts consistent and dependency-free (Python 3 stdlib + vanilla CSS/JS). Keep local review corpora and demos inside gitignored `local/`.
