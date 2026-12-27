#!/usr/bin/env python3
"""Tests for Game Localization QA Lite (MIT). Run: python3 -I -m unittest discover -s tests"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "l10n_lite.py"
SAMPLES = ROOT / "samples"


def run(*a: str) -> tuple[int, str]:
    p = subprocess.run([sys.executable, "-I", str(CLI), *a], capture_output=True, text=True)
    return p.returncode, p.stdout


class TestLite(unittest.TestCase):
    def test_clean_sample_passes(self):
        rc, out = run("--json", "scan", str(SAMPLES / "clean_godot.csv"))
        data = json.loads(out)
        self.assertEqual(rc, 0)
        self.assertTrue(data["clean"])
        self.assertEqual(data["coverage"]["fr"], [4, 4])

    def test_broken_sample_catches_errors(self):
        rc, out = run("--json", "scan", str(SAMPLES / "broken_spreadsheet.csv"))
        data = json.loads(out)
        self.assertEqual(rc, 1)
        codes = {f["code"] for f in data["findings"]}
        for want in ("CSV_STRAY_QUOTE", "PLACEHOLDER_MISMATCH", "MISSING_TRANSLATION", "SPREADSHEET_MANGLED_ID", "KEY_DUPLICATE"):
            self.assertIn(want, codes, f"{want} missing from {sorted(codes)}")

    def test_coverage_command(self):
        rc, out = run("coverage", str(SAMPLES / "broken_spreadsheet.csv"))
        self.assertEqual(rc, 1)
        self.assertIn("fr:", out)

    def test_rejects_non_csv_and_missing(self):
        self.assertEqual(run("scan", str(SAMPLES / "missing.csv"))[0], 2)
        po = SAMPLES / "tmp_test.po"
        try:
            po.write_text('msgid ""\nmsgstr ""\n', encoding="utf-8")
            self.assertEqual(run("scan", str(po))[0], 2)
        finally:
            if po.exists():
                po.unlink()

    def test_no_pro_leakage(self):
        src = CLI.read_text(encoding="utf-8")
        for banned in ("parse_po", "export_godot_csv", "export_unity_csv", "export_po", "serialize_csv", "STALE_TRANSLATION", "MARKUP_MISMATCH", "dialogue"):
            self.assertNotIn(banned, src, banned)
        self.assertEqual({p.name for p in ROOT.glob("*.py")}, {"l10n_lite.py"})


if __name__ == "__main__":
    unittest.main()
