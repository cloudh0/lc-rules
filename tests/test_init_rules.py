from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "skills" / "lc-rules" / "scripts" / "init_rules.py"


def run_script(target: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--target", str(target), *args],
        check=False,
        capture_output=True,
        text=True,
    )


class InitRulesTest(unittest.TestCase):
    def test_preview_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            result = run_script(target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Preview only", result.stdout)
            self.assertFalse((target / "rules").exists())
            self.assertFalse((target / "AGENTS.md").exists())

    def test_apply_and_repeat_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            first = run_script(target, "--apply")
            self.assertEqual(first.returncode, 0, first.stderr)
            guidance = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(guidance.count("<!-- lc-rules:start -->"), 1)
            self.assertTrue((target / "rules" / "RULES.md").is_file())

            second = run_script(target, "--apply")
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("Applied 0 file change(s).", second.stdout)
            repeated = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(repeated.count("<!-- lc-rules:start -->"), 1)

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("OK: LC Rules", checked.stdout)

    def test_existing_rule_is_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            existing = target / "rules" / "CRITICAL.md"
            existing.parent.mkdir(parents=True)
            existing.write_text("# Project critical rules\n", encoding="utf-8")

            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("PRESERVE  rules/CRITICAL.md", result.stdout)
            self.assertEqual(
                existing.read_text(encoding="utf-8"),
                "# Project critical rules\n",
            )

    def test_malformed_marker_blocks_all_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text("<!-- lc-rules:start -->\n", encoding="utf-8")

            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("malformed LC Rules marker block", result.stderr)
            self.assertFalse((target / "rules").exists())

    def test_reversed_marker_blocks_all_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text(
                "<!-- lc-rules:end -->\n<!-- lc-rules:start -->\n",
                encoding="utf-8",
            )

            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("malformed LC Rules marker order", result.stderr)
            self.assertFalse((target / "rules").exists())


if __name__ == "__main__":
    unittest.main()
