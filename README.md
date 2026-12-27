# Game Localization QA Lite - Zero-API CSV Linter (MIT)

<p align="center"><a href="https://p054007089.itch.io/game-localization-string-studio"><img src="https://img.itch.zone/aW1nLzM1MDU3MDExLmdpZg==/original/e32Qfh.gif" alt="Localization String & Missing-Key Studio preview" width="520" /></a></p>

[![License: MIT](https://img.shields.io/badge/License-MIT-brightgreen.svg)](LICENSE)
[![Python: 3.9+ stdlib](https://img.shields.io/badge/Python-3.9%2B_zero_deps-blue.svg)](#quick-start)

A tiny, **100% offline** Python 3.9+ linter that catches the three bugs that quietly break multi-language indie games: broken spreadsheet CSV quoting, dropped or mismatched `{0}` / `%s` / `%d` / `{name}` placeholders, and missing or duplicate keys.

- **Zero network calls, zero translation APIs, zero third-party packages.**
- [Pro Studio ($4.99 with code `LAUNCH`, regular $6.99)](https://hocheung5.gumroad.com/l/game-localization-string-studio/LAUNCH) adds Gettext `.po` / plural checks, markup tags, stale-translation diffs, RFC-4180 quote normalization, Godot 4 / Unity / JSON / PO exports, Dialogue Studio CSV merge, 6 multi-locale sample sets, and an offline HTML heatmap studio.

## Quick start

```bash
git clone <this-repo-url>
cd game-localization-qa-lite

python3 l10n_lite.py scan samples/clean_godot.csv
python3 l10n_lite.py scan samples/broken_spreadsheet.csv
python3 l10n_lite.py coverage samples/broken_spreadsheet.csv
python3 -I -m unittest discover -s tests
```

Add `--json` for machine-readable CI output. Exit codes: `0` clean, `1` errors found, `2` usage / input error.

## Lite (MIT) vs Pro Studio

| Capability | Lite (this repo, MIT) | [Pro Studio ($4.99 w/ `LAUNCH`, Reg. $6.99)](https://hocheung5.gumroad.com/l/game-localization-string-studio/LAUNCH) |
| :--- | :---: | :---: |
| Offline CSV quote, placeholder, duplicate &amp; missing-key checks | Included | Included |
| Per-locale coverage summary (`--json` + CI exit codes) | Included | Included |
| Godot 4 Gettext `.po` &amp; plural count checks + fuzzy flags | - | Included |
| Unity String Table CSV, JSON &amp; Dialogue Studio CSV merge | - | Included |
| `diff` stale-translation audit + `fix-quotes` RFC-4180 normalizer | - | Included |
| Exports: Godot CSV, Unity CSV, JSON, Gettext `.po` | - | Included |
| Offline Pro HTML heatmap studio + 6 sample sets | - | Included |

## Honest scope

- Offline QA only — no machine translation or external APIs.
- Written to documented Godot 4.x CSV and Unity String Table specifications and verified by automated unit tests; not imported inside a live editor binary.
- Lite checks `.csv` files only. AI coding and documentation assistants were used while authoring. MIT licensed.
