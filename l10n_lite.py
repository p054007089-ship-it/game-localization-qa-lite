#!/usr/bin/env python3
"""
Game Localization QA Lite (MIT) - free, offline, zero-dependency CSV linter (Python 3.9+ standard library).

Commands:
  scan <file.csv> [--locale CODE] [--json]   check CSV quotes, placeholders, missing keys & duplicate keys
  coverage <file.csv> [--base CODE] [--json] print per-locale translation coverage summary

Exit codes: 0 clean, 1 errors found, 2 usage / input error.
Zero network calls, zero translation APIs, zero third-party packages.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any

VERSION = "1.0.0"

BRACE_RE = re.compile(r"\{[A-Za-z0-9_.:]*\}")
PRINTF_RE = re.compile(r"%(?:\d+\$)?[-+0#]*\d*(?:\.\d+)?(?:ll|l|h)?[sdifgxXeEcuo]")
POS_RE = re.compile(r"%\d+\$")
MANGLED_ID_RES = [
    re.compile(p)
    for p in (
        r"^\d{1,2}-[A-Za-z]{3}$",
        r"^[A-Za-z]{3}-\d{1,2}$",
        r"^\d{4}-\d{2}-\d{2}$",
        r"^\d{1,2}/\d{1,2}(/\d{2,4})?$",
        r"^\d+(\.\d+)?[eE]\+\d+$",
    )
]
KEY_COLS = {"key", "id", "name", "string_id", "msgid"}


def _finding(severity: str, code: str, message: str, key: str = "", locale: str = "", line: int = 0, file: str = "") -> dict[str, Any]:
    return {"severity": severity, "code": code, "message": message, "key": key, "locale": locale, "line": line, "file": file}


def parse_csv_basic(text: str, file: str = "") -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    findings: list[dict[str, Any]] = []
    if text.startswith("\ufeff"):
        text = text[1:]
        findings.append(_finding("info", "CSV_BOM", "File starts with a UTF-8 BOM.", line=1, file=file))
    delim = ","
    first_nl = re.search(r"[\r\n]", text)
    head = text[:first_nl.start()] if first_nl else text
    counts = {",": head.count(","), ";": head.count(";"), "\t": head.count("\t")}
    best = counts[","]
    for d in (";", "\t"):
        if counts[d] > best:
            best, delim = counts[d], d
    if delim != ",":
        findings.append(_finding("warn", "CSV_NONSTANDARD_DELIMITER", "Delimiter is not a comma.", line=1, file=file))

    rows: list[dict[str, Any]] = []
    n, i, line = len(text), 0, 1
    cells: list[str] = []
    rec_line, new_rec, any_q = 1, True, False
    while True:
        if new_rec:
            rec_line, cells, any_q, new_rec = line, [], False, False
        if i < n and text[i] == '"':
            any_q = True
            open_line = line
            i += 1
            buf: list[str] = []
            closed = False
            while i < n:
                ch = text[i]
                if ch == '"':
                    if i + 1 < n and text[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    nxt = text[i + 1] if i + 1 < n else None
                    if nxt is None or nxt == delim or nxt in "\r\n":
                        i += 1
                        closed = True
                        break
                    findings.append(_finding("error", "CSV_STRAY_QUOTE", "Unescaped quote inside a quoted field.", line=line, file=file))
                    buf.append('"')
                    i += 1
                    continue
                if ch == "\r":
                    i += 2 if (i + 1 < n and text[i + 1] == "\n") else 1
                    buf.append("\n")
                    line += 1
                    continue
                if ch == "\n":
                    buf.append("\n")
                    line += 1
                    i += 1
                    continue
                buf.append(ch)
                i += 1
            if not closed:
                findings.append(_finding("error", "CSV_UNTERMINATED_QUOTE", f"Quoted field opened on line {open_line} is not closed.", line=open_line, file=file))
            cells.append("".join(buf))
        else:
            start = i
            while i < n and text[i] != delim and text[i] not in "\r\n":
                i += 1
            fld = text[start:i]
            if '"' in fld:
                findings.append(_finding("error", "CSV_STRAY_QUOTE", "Quote character inside an unquoted field.", line=line, file=file))
            cells.append(fld)
        if i >= n:
            if not (len(cells) == 1 and cells[0] == "" and not any_q):
                rows.append({"line": rec_line, "cells": cells})
            break
        ch = text[i]
        if ch == delim:
            i += 1
            continue
        if ch == "\r":
            i += 2 if (i + 1 < n and text[i + 1] == "\n") else 1
        else:
            i += 1
        line += 1
        if not (len(cells) == 1 and cells[0] == "" and not any_q):
            rows.append({"line": rec_line, "cells": cells})
        new_rec = True
        if i >= n:
            break
    return rows, findings


def placeholders(text: str) -> list[str]:
    clean = text.replace("%%", "")
    out = BRACE_RE.findall(clean)
    out += [POS_RE.sub("%", tok, count=1) if POS_RE.match(tok) else tok for tok in PRINTF_RE.findall(clean)]
    return sorted(out)


def scan_csv(path: str, base_override: str | None = None) -> dict[str, Any]:
    with open(path, "rb") as fh:
        raw = fh.read()
    name = os.path.basename(path)
    findings: list[dict[str, Any]] = []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
        findings.append(_finding("error", "CSV_ENCODING_NOT_UTF8", "File is not valid UTF-8.", file=name))
    rows, syn = parse_csv_basic(text, name)
    findings.extend(syn)
    if not rows:
        findings.append(_finding("error", "CSV_UNKNOWN_LAYOUT", "File has no rows.", line=1, file=name))
        return {"ok": True, "clean": False, "error_count": 1, "warn_count": 0, "info_count": 0, "coverage": {}, "findings": findings}
    header = [c.strip() for c in rows[0]["cells"]]
    low = [c.lower() for c in header]
    if low and low[0] == "keys":
        locales = [(i, header[i]) for i in range(1, len(header)) if header[i] and not low[i].startswith("?")]
    elif low and low[0] in KEY_COLS and len(header) >= 3:
        locales = [(i, header[i]) for i in range(1, len(header)) if header[i]]
    else:
        findings.append(_finding("error", "CSV_UNKNOWN_LAYOUT", "Header must start with keys or key/id followed by 2+ locale columns.", line=1, file=name))
        ec = sum(1 for f in findings if f["severity"] == "error")
        return {"ok": True, "clean": False, "error_count": ec, "warn_count": 0, "info_count": 0, "coverage": {}, "findings": findings}

    loc_names = [loc for _, loc in locales]
    base = base_override if base_override in loc_names else ("en" if "en" in loc_names else loc_names[0])
    seen_keys: dict[str, dict[str, str]] = {}
    for r in rows[1:]:
        cells = r["cells"]
        if len(cells) != len(header):
            findings.append(_finding("error", "CSV_COLUMN_COUNT", f"Row has {len(cells)} cell(s); header has {len(header)}.", line=r["line"], file=name))
            cells = (cells + [""] * len(header))[:len(header)]
        key = cells[0]
        if key == "":
            findings.append(_finding("error", "KEY_EMPTY", "Row has an empty key.", line=r["line"], file=name))
        elif any(rx.match(key) for rx in MANGLED_ID_RES):
            findings.append(_finding("warn", "SPREADSHEET_MANGLED_ID", "Key looks auto-converted by a spreadsheet.", key=key, line=r["line"], file=name))
        bucket = seen_keys.setdefault(key, {})
        for ci, loc in locales:
            if loc in bucket:
                findings.append(_finding("error", "KEY_DUPLICATE", "Duplicate key for this locale.", key=key, locale=loc, line=r["line"], file=name))
                continue
            bucket[loc] = cells[ci]

    for key, bucket in seen_keys.items():
        btxt = bucket.get(base, "")
        for loc in loc_names:
            if loc == base:
                continue
            ttxt = bucket.get(loc, "")
            if btxt.strip() and not ttxt.strip():
                findings.append(_finding("warn", "MISSING_TRANSLATION", "Translation is missing or empty.", key=key, locale=loc, file=name))
                continue
            if not btxt.strip():
                continue
            if placeholders(btxt) != placeholders(ttxt):
                findings.append(_finding("error", "PLACEHOLDER_MISMATCH", f"Placeholders differ: base {placeholders(btxt)} vs {placeholders(ttxt)}.", key=key, locale=loc, file=name))

    coverage: dict[str, list[int]] = {}
    den = sum(1 for b in seen_keys.values() if b.get(base, "").strip())
    for loc in loc_names:
        if loc == base:
            continue
        num = sum(1 for b in seen_keys.values() if b.get(base, "").strip() and b.get(loc, "").strip())
        coverage[loc] = [num, den]
    ec = sum(1 for f in findings if f["severity"] == "error")
    wc = sum(1 for f in findings if f["severity"] == "warn")
    ic = sum(1 for f in findings if f["severity"] == "info")
    return {"ok": True, "clean": ec == 0, "base": base, "locales": loc_names, "key_count": len(seen_keys),
            "coverage": coverage, "error_count": ec, "warn_count": wc, "info_count": ic, "findings": findings}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    json_mode = "--json" in argv
    rest = [a for a in argv if a != "--json"]
    ap = argparse.ArgumentParser(prog="l10n-lite", description="Game Localization QA Lite (MIT): read-only CSV linter.")
    ap.add_argument("--version", action="version", version=f"l10n-lite {VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cname in ("scan", "coverage"):
        p = sub.add_parser(cname)
        p.add_argument("csv_file")
        p.add_argument("--base")
    try:
        args = ap.parse_args(rest)
    except SystemExit as se:
        return int(se.code) if isinstance(se.code, int) else 2
    if not os.path.isfile(args.csv_file):
        msg = f"File not found: {args.csv_file}"
        print(json.dumps({"ok": False, "error": msg}, indent=2) if json_mode else f"[FAIL] {msg}")
        return 2
    if not args.csv_file.lower().endswith(".csv"):
        msg = "Lite supports .csv files only (PO/JSON/Dialogue merge and exports are in Pro)."
        print(json.dumps({"ok": False, "error": msg}, indent=2) if json_mode else f"[FAIL] {msg}")
        return 2
    res = scan_csv(args.csv_file, args.base)
    if json_mode:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif args.cmd == "coverage":
        print(f"base={res['base']}  keys={res['key_count']}")
        for loc, (num, den) in res["coverage"].items():
            pct = f"{(100.0 * num / den):.1f}%" if den else "0.0%"
            print(f"  {loc}: {num}/{den} ({pct})")
    else:
        tag = {"error": "[ERR] ", "warn": "[WARN]", "info": "[INFO]"}
        for f in res["findings"]:
            where = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            kl = (f" key={f['key']}" if f["key"] else "") + (f" [{f['locale']}]" if f["locale"] else "")
            print(f"{tag[f['severity']]} {f['code']:<24} {where}{kl} - {f['message']}")
        print(f"-- {res['error_count']} error(s), {res['warn_count']} warning(s), {res['info_count']} info")
    return 1 if res["error_count"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
