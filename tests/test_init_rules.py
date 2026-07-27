from __future__ import annotations

import hashlib
import json
import re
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


def write_git_guidance(target: Path) -> None:
    git_directory = target / "rules" / "git"
    git_directory.mkdir(parents=True, exist_ok=True)
    documents = {
        "WORKFLOW.md": "# Git Workflow\n\nEnglish | [한국어](./WORKFLOW.ko.md)\n",
        "WORKFLOW.ko.md": "# Git 워크플로\n\n[English](./WORKFLOW.md) | 한국어\n",
        "BRANCHING.md": "# Branching Policy\n\nEnglish | [한국어](./BRANCHING.ko.md)\n",
        "BRANCHING.ko.md": "# 브랜치 정책\n\n[English](./BRANCHING.md) | 한국어\n",
    }
    for name, content in documents.items():
        (git_directory / name).write_text(content, encoding="utf-8")


def complete_git_configuration() -> dict[str, str]:
    return {
        "strategy": "github-flow",
        "workflowFile": "rules/git/WORKFLOW.md",
        "workflowFileKo": "rules/git/WORKFLOW.ko.md",
        "policyFile": "rules/git/BRANCHING.md",
        "policyFileKo": "rules/git/BRANCHING.ko.md",
    }


def snapshot_files(target: Path) -> dict[str, bytes]:
    return {
        path.relative_to(target).as_posix(): path.read_bytes()
        for path in sorted(target.rglob("*"))
        if path.is_file()
    }


class InitRulesTest(unittest.TestCase):
    def test_context_documents_stay_within_line_budget(self) -> None:
        skill_root = REPO_ROOT / "skills" / "lc-rules"
        documents = [
            skill_root / "SKILL.md",
            *sorted((skill_root / "references").glob("*.md")),
            *sorted((skill_root / "assets" / "git-guidance").glob("*.md")),
        ]
        for document in documents:
            with self.subTest(document=document.name):
                line_count = len(document.read_text(encoding="utf-8").splitlines())
                self.assertLessEqual(line_count, 500)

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
            self.assertTrue((target / "rules" / "team" / "RULES.md").is_file())
            self.assertTrue((target / "rules" / "git" / "RULES.md").is_file())
            self.assertFalse((target / "rules" / "git" / "WORKFLOW.md").exists())
            self.assertFalse((target / "rules" / "git" / "BRANCHING.md").exists())

            second = run_script(target, "--apply")
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("Applied 0 file change(s).", second.stdout)
            repeated = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertEqual(repeated.count("<!-- lc-rules:start -->"), 1)

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("BASELINE_READY: LC Rules", checked.stdout)

    def test_untouched_managed_file_is_upgraded_from_recorded_hash(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            router = target / "rules" / "RULES.md"
            old_router = "# LC Rules Router\n\nOld managed router.\n"
            router.write_text(old_router, encoding="utf-8")
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["version"] = "0.1.0"
            state["managedFiles"]["rules/RULES.md"] = hashlib.sha256(
                old_router.encode("utf-8")
            ).hexdigest()
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            upgraded = run_script(target, "--apply")
            self.assertEqual(upgraded.returncode, 0, upgraded.stderr)
            self.assertIn("UPDATE    rules/RULES.md", upgraded.stdout)
            self.assertIn("team/RULES.md", router.read_text(encoding="utf-8"))
            current = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(current["version"], "0.2.0")
            self.assertEqual(current["conflictingFiles"], {})

    def test_edited_managed_file_conflicts_until_explicitly_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            router = target / "rules" / "RULES.md"
            router.write_text("# Team-owned router\n", encoding="utf-8")

            repeated = run_script(target, "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertIn("CONFLICT  rules/RULES.md", repeated.stdout)
            self.assertIn("rules/RULES.md", state["conflictingFiles"])
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("managed-file conflicts", checked.stderr)

            observed_hash = hashlib.sha256(router.read_bytes()).hexdigest()
            accepted = run_script(
                target,
                "--accept-preserved",
                f"rules/RULES.md={observed_hash}",
                "--apply",
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            self.assertIn("RELEASE   rules/RULES.md", accepted.stdout)
            state = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertNotIn("rules/RULES.md", state["managedFiles"])
            self.assertEqual(state["conflictingFiles"], {})
            self.assertEqual(state["acceptedFiles"]["rules/RULES.md"], observed_hash)
            self.assertEqual(run_script(target, "--check").returncode, 0)

    def test_acceptance_is_scoped_and_hash_bound(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            first = target / "rules" / "RULES.md"
            second = target / "rules" / "qa" / "RULES.md"
            first.write_text("# First team-owned file\n", encoding="utf-8")
            second.write_text("# Second unexpected drift\n", encoding="utf-8")
            first_hash = hashlib.sha256(first.read_bytes()).hexdigest()

            accepted = run_script(
                target,
                "--accept-preserved",
                f"rules/RULES.md={first_hash}",
                "--apply",
            )
            self.assertEqual(accepted.returncode, 0, accepted.stderr)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertNotIn("rules/RULES.md", state["conflictingFiles"])
            self.assertIn("rules/qa/RULES.md", state["conflictingFiles"])
            self.assertEqual(run_script(target, "--check").returncode, 2)

            stale = run_script(
                target,
                "--accept-preserved",
                f"rules/qa/RULES.md={'0' * 64}",
                "--apply",
            )
            self.assertEqual(stale.returncode, 2)
            self.assertIn("hash no longer matches", stale.stderr)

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

    def test_project_owned_file_is_not_reacquired_when_it_matches_template(self) -> None:
        template = (
            REPO_ROOT
            / "skills"
            / "lc-rules"
            / "assets"
            / "starter"
            / "rules"
            / "CRITICAL.md"
        ).read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            critical = target / "rules" / "CRITICAL.md"
            critical.parent.mkdir(parents=True)
            critical.write_text("# Project-owned\n", encoding="utf-8")
            self.assertEqual(run_script(target, "--apply").returncode, 0)

            critical.write_text(template, encoding="utf-8")
            repeated = run_script(target, "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("PRESERVE  rules/CRITICAL.md", repeated.stdout)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertIn("rules/CRITICAL.md", state["preservedFiles"])
            self.assertNotIn("rules/CRITICAL.md", state["managedFiles"])

    def test_released_file_remains_project_owned_when_it_matches_template(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            router = target / "rules" / "RULES.md"
            router.write_text("# Released project router\n", encoding="utf-8")
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            observed_hash = hashlib.sha256(router.read_bytes()).hexdigest()
            released = run_script(
                target,
                "--accept-preserved",
                f"rules/RULES.md={observed_hash}",
                "--apply",
            )
            self.assertEqual(released.returncode, 0, released.stderr)

            template = (
                REPO_ROOT
                / "skills"
                / "lc-rules"
                / "assets"
                / "starter"
                / "rules"
                / "RULES.md"
            ).read_text(encoding="utf-8")
            router.write_text(template, encoding="utf-8")
            repeated = run_script(target, "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("PRESERVE  rules/RULES.md", repeated.stdout)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertIn("rules/RULES.md", state["preservedFiles"])
            self.assertIn("rules/RULES.md", state["acceptedFiles"])
            self.assertNotIn("rules/RULES.md", state["managedFiles"])

    def test_replaying_an_exact_ownership_release_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            router = target / "rules" / "RULES.md"
            router.write_text("# Released project router\n", encoding="utf-8")
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            observed_hash = hashlib.sha256(router.read_bytes()).hexdigest()
            arguments = (
                "--accept-preserved",
                f"rules/RULES.md={observed_hash}",
                "--apply",
            )
            self.assertEqual(run_script(target, *arguments).returncode, 0)
            repeated = run_script(target, *arguments)
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("PRESERVE  rules/RULES.md", repeated.stdout)
            self.assertIn("Applied 0 file change(s).", repeated.stdout)

    def test_configuration_is_preserved_on_repeat_apply(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            first = run_script(target, "--apply")
            self.assertEqual(first.returncode, 0, first.stderr)

            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "evidenceMode": "greenfield",
                "gitStrategy": "github-flow",
            }
            state_path.write_text(
                f"{json.dumps(state, indent=2)}\n",
                encoding="utf-8",
            )

            repeated = run_script(target, "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            preserved = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(preserved["schemaVersion"], 2)
            self.assertEqual(
                preserved["configuration"],
                {
                    "evidenceMode": "greenfield",
                    "gitStrategy": "github-flow",
                },
            )

    def test_unknown_legacy_state_metadata_is_not_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["evidenceMode"] = "legacy-top-level"
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            self.assertEqual(run_script(target, "--apply").returncode, 0)
            repeated = json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(repeated["evidenceMode"], "legacy-top-level")

    def test_specific_agent_replaces_existing_instruction_tracking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--agent", "all", "--apply").returncode, 0)
            self.assertEqual(run_script(target, "--agent", "claude", "--apply").returncode, 0)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertEqual(state["instructionFiles"], ["CLAUDE.md"])
            (target / "AGENTS.md").unlink()
            (target / "GEMINI.md").unlink()
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_agent_auto_keeps_tracked_and_adds_detected_entry_points(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(
                run_script(target, "--agent", "codex", "--apply").returncode,
                0,
            )
            (target / "CLAUDE.md").write_text(
                "# Existing Claude instructions\n", encoding="utf-8"
            )
            applied = run_script(target, "--agent", "auto", "--apply")
            self.assertEqual(applied.returncode, 0, applied.stderr)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                state["instructionFiles"], ["AGENTS.md", "CLAUDE.md"]
            )

    def test_first_marker_append_preserves_existing_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text("# Existing  \n", encoding="utf-8")
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            self.assertTrue(agents.read_text(encoding="utf-8").startswith("# Existing  \n\n"))

    def test_marker_replacement_preserves_crlf_content_outside_block(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            prefix = b"# Existing instructions\r\n\r\nKeep this prefix.\r\n"
            stale = (
                b"<!-- lc-rules:start -->\r\n"
                b"stale\r\n"
                b"<!-- lc-rules:end -->"
            )
            suffix = b"\r\n\r\n## Tail\r\nKeep this suffix.\r\n"
            agents.write_bytes(prefix + stale + suffix)

            applied = run_script(target, "--apply")
            self.assertEqual(applied.returncode, 0, applied.stderr)
            rendered = agents.read_bytes()
            self.assertTrue(rendered.startswith(prefix))
            self.assertTrue(rendered.endswith(suffix))
            self.assertEqual(rendered.count(b"<!-- lc-rules:start -->"), 1)
            self.assertNotIn(b"stale", rendered)

            repeated = run_script(target, "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("Applied 0 file change(s).", repeated.stdout)
            self.assertEqual(agents.read_bytes(), rendered)

    def test_agent_all_preserves_each_entry_point_outside_its_marker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            originals: dict[str, tuple[bytes, bytes]] = {}
            for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
                prefix = f"# {name} prefix\n".encode()
                suffix = f"\n## {name} suffix\n".encode()
                originals[name] = (prefix, suffix)
                (target / name).write_bytes(
                    prefix
                    + b"<!-- lc-rules:start -->\nstale\n<!-- lc-rules:end -->"
                    + suffix
                )

            applied = run_script(target, "--agent", "all", "--apply")
            self.assertEqual(applied.returncode, 0, applied.stderr)
            for name, (prefix, suffix) in originals.items():
                with self.subTest(name=name):
                    rendered = (target / name).read_bytes()
                    self.assertTrue(rendered.startswith(prefix))
                    self.assertTrue(rendered.endswith(suffix))
                    self.assertNotIn(b"stale", rendered)

            repeated = run_script(target, "--agent", "all", "--apply")
            self.assertEqual(repeated.returncode, 0, repeated.stderr)
            self.assertIn("Applied 0 file change(s).", repeated.stdout)

    def test_marker_example_inside_fence_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            agents = target / "AGENTS.md"
            agents.write_text(
                "```md\n<!-- lc-rules:start -->\n<!-- lc-rules:end -->\n```\n",
                encoding="utf-8",
            )
            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 0, result.stderr)
            content = agents.read_text(encoding="utf-8")
            self.assertEqual(content.count("<!-- lc-rules:start -->"), 2)

    def test_inline_and_nested_fence_marker_examples_are_ignored(self) -> None:
        cases = {
            "inline": "Document `<!-- lc-rules:start -->` here.\n",
            "indented": "    <!-- lc-rules:start -->\n",
            "long-fence": (
                "````md\n```md\n<!-- lc-rules:start -->\n"
                "<!-- lc-rules:end -->\n```\n````\n"
            ),
            "blockquote": (
                "> ```md\n> <!-- lc-rules:start -->\n"
                "> <!-- lc-rules:end -->\n> ```\n"
            ),
        }
        for name, initial in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                agents = target / "AGENTS.md"
                agents.write_text(initial, encoding="utf-8")
                result = run_script(target, "--apply")
                self.assertEqual(result.returncode, 0, result.stderr)
                repeated = run_script(target, "--apply")
                self.assertEqual(repeated.returncode, 0, repeated.stderr)
                self.assertIn("Applied 0 file change(s).", repeated.stdout)
                self.assertEqual(run_script(target, "--check").returncode, 0)

    def test_unterminated_fence_blocks_all_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / "AGENTS.md").write_text("```md\nnot closed\n", encoding="utf-8")
            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("unterminated Markdown fence", result.stderr)
            self.assertFalse((target / "rules").exists())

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

    def test_check_rejects_reversed_marker(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            (target / "AGENTS.md").write_text(
                "<!-- lc-rules:end -->\n<!-- lc-rules:start -->\n",
                encoding="utf-8",
            )
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("marker order", checked.stderr)

    def test_check_rejects_root_guidance_body_drift(self) -> None:
        bodies = {
            "empty": "<!-- lc-rules:start -->\n<!-- lc-rules:end -->\n",
            "wrong": (
                "<!-- lc-rules:start -->\n"
                "Use `rules/RULES.md` only as an optional example.\n"
                "<!-- lc-rules:end -->\n"
            ),
            "fenced-only": (
                "<!-- lc-rules:start -->\n"
                "```md\nRead `rules/CRITICAL.md` and `rules/RULES.md`.\n```\n"
                "<!-- lc-rules:end -->\n"
            ),
        }
        for name, body in bodies.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                agents = target / "AGENTS.md"
                agents.write_text(body, encoding="utf-8")

                checked = run_script(target, "--check")
                self.assertEqual(checked.returncode, 2)
                self.assertIn("guidance block has drifted", checked.stderr)

                repaired = run_script(target, "--apply")
                self.assertEqual(repaired.returncode, 0, repaired.stderr)
                self.assertEqual(run_script(target, "--check").returncode, 0)

    def test_check_accepts_canonical_guidance_with_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            agents = target / "AGENTS.md"
            canonical = agents.read_text(encoding="utf-8")
            agents.write_bytes(canonical.replace("\n", "\r\n").encode("utf-8"))
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_check_rejects_managed_file_drift(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            (target / "rules" / "qa" / "RULES.md").write_text(
                "unexpected drift\n", encoding="utf-8"
            )
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("has drifted", checked.stderr)

    def test_complete_configuration_checks_git_and_nested_router(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            write_git_guidance(target)
            nested_router = target / "apps" / "web" / "rules" / "RULES.md"
            nested_router.parent.mkdir(parents=True)
            nested_router.write_text(
                "# Nested\n\nRead `../../../rules/CRITICAL.md`, then follow "
                "`../../../rules/RULES.md`.\n",
                encoding="utf-8",
            )
            nested_agents = target / "apps" / "web" / "AGENTS.md"
            nested_agents.write_text(
                "<!-- lc-rules:start -->\n"
                "Before working in this project, use `rules/RULES.md` to load the shared "
                "workspace rules and the nearest project-specific branches.\n"
                "Before any Git operation, use that router to load the shared Git rules "
                "and every routed branch policy.\n"
                "<!-- lc-rules:end -->\n",
                encoding="utf-8",
            )
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "complete",
                "evidence": {
                    "mode": "existing",
                    "versions": {},
                    "sources": [],
                    "researchedAt": "2026-07-26",
                },
                "git": complete_git_configuration(),
                "projects": [
                    {
                        "path": "apps/web",
                        "router": "apps/web/rules/RULES.md",
                        "parentRouter": "rules/RULES.md",
                        "instructionFiles": ["apps/web/AGENTS.md"],
                    }
                ],
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("COMPLETE: LC Rules", checked.stdout)

            nested_agents.write_bytes(
                nested_agents.read_bytes().replace(b"\n", b"\r\n")
            )
            crlf_checked = run_script(target, "--check")
            self.assertEqual(crlf_checked.returncode, 0, crlf_checked.stderr)

            nested_router.write_text(
                "# Nested\n\n<!-- Read `../../../rules/CRITICAL.md`, then follow "
                "`../../../rules/RULES.md`. -->\n",
                encoding="utf-8",
            )
            commented = run_script(target, "--check")
            self.assertEqual(commented.returncode, 2)
            self.assertIn("does not actively reference", commented.stderr)

            nested_router.write_text(
                "# Nested\n\nWrong `../../rules/CRITICAL.md` and "
                "`../../rules/RULES.md` links.\n",
                encoding="utf-8",
            )
            wrong_depth = run_script(target, "--check")
            self.assertEqual(wrong_depth.returncode, 2)
            self.assertIn("does not actively reference", wrong_depth.stderr)

    def test_complete_configuration_requires_all_bilingual_git_documents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            write_git_guidance(target)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            git_configuration = complete_git_configuration()
            git_configuration.pop("policyFileKo")
            state["configuration"] = {
                "status": "complete",
                "evidence": {
                    "mode": "greenfield",
                    "versions": {},
                    "sources": [],
                    "researchedAt": "2026-07-26",
                },
                "git": git_configuration,
                "projects": [],
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("requires bilingual Git documents", checked.stderr)
            self.assertIn("policyFileKo", checked.stderr)

    def test_complete_configuration_requires_distinct_git_documents(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "complete",
                "evidence": {
                    "mode": "existing",
                    "versions": {},
                    "sources": [],
                    "researchedAt": "2026-07-27",
                },
                "git": {
                    "strategy": "github-flow",
                    "workflowFile": "rules/git/WORKFLOW.md",
                    "workflowFileKo": "rules/git/WORKFLOW.ko.md",
                    "policyFile": "rules/git/WORKFLOW.md",
                    "policyFileKo": "rules/git/WORKFLOW.ko.md",
                },
                "projects": [],
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("document paths must be distinct", checked.stderr)

    def test_baseline_git_strategy_does_not_imply_document_paths(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "baseline",
                "git": {"strategy": "github-flow"},
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertIn("BASELINE_READY", checked.stdout)

    def test_complete_configuration_rejects_unresolved_git_template_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            write_git_guidance(target)
            branching = target / "rules" / "git" / "BRANCHING.md"
            branching.write_text(
                "# Branching Policy\n\n"
                "English | [한국어](./BRANCHING.ko.md)\n\n"
                "Strategy: `{{strategy}}`\n",
                encoding="utf-8",
            )
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "complete",
                "evidence": {
                    "mode": "greenfield",
                    "versions": {},
                    "sources": [],
                    "researchedAt": "2026-07-26",
                },
                "git": complete_git_configuration(),
                "projects": [],
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("contains template tokens", checked.stderr)

    def test_nested_project_may_omit_instruction_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            nested_router = target / "apps" / "web" / "rules" / "RULES.md"
            nested_router.parent.mkdir(parents=True)
            nested_router.write_text(
                "# Nested\n\nRead `../../../rules/CRITICAL.md`, then follow "
                "`../../../rules/RULES.md`.\n",
                encoding="utf-8",
            )
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "projects": [
                    {
                        "path": "apps/web",
                        "router": "apps/web/rules/RULES.md",
                        "parentRouter": "rules/RULES.md",
                    }
                ]
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")

            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            self.assertNotIn("Traceback", checked.stderr)

            state["configuration"]["projects"][0]["instructionFiles"] = "AGENTS.md"
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            malformed = run_script(target, "--check")
            self.assertEqual(malformed.returncode, 2)
            self.assertIn("must be an array of strings", malformed.stderr)
            self.assertNotIn("Traceback", malformed.stderr)

    def test_state_must_be_an_object(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            state_path = target / ".leecat" / "lc-rules.json"
            state_path.parent.mkdir()
            state_path.write_text("[]\n", encoding="utf-8")
            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("state must be an object", result.stderr)

    def test_missing_corrupt_stale_and_future_state_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            missing = run_script(target, "--check")
            self.assertEqual(missing.returncode, 2)
            self.assertIn("state file not found", missing.stderr)

            state_path = target / ".leecat" / "lc-rules.json"
            state_path.parent.mkdir()
            state_path.write_text("{broken\n", encoding="utf-8")
            corrupt = run_script(target, "--apply")
            self.assertEqual(corrupt.returncode, 2)
            self.assertIn("invalid LC Rules state", corrupt.stderr)

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["version"] = "0.1.0"
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            self.assertIn("stale LC Rules", run_script(target, "--check").stderr)

            state["version"] = "0.2.0"
            state["schemaVersion"] = 99
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            future = run_script(target, "--check")
            self.assertEqual(future.returncode, 2)
            self.assertIn("unsupported future schemaVersion", future.stderr)

    def test_check_rejects_missing_inventory_and_preserved_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["managedFiles"].pop("rules/team/RULES.md")
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("starter inventory mismatch", checked.stderr)

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            team_rules = target / "rules" / "team" / "RULES.md"
            team_rules.parent.mkdir(parents=True)
            team_rules.write_text("# Project-owned team rules\n", encoding="utf-8")
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            team_rules.unlink()
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("preserved project file not found", checked.stderr)
            applied = run_script(target, "--apply")
            self.assertEqual(applied.returncode, 2)
            self.assertIn("project-owned starter file is missing", applied.stderr)

            team_rules.write_text("# Restored team rules\n", encoding="utf-8")
            restored = run_script(target, "--apply")
            self.assertEqual(restored.returncode, 0, restored.stderr)
            self.assertEqual(run_script(target, "--check").returncode, 0)

    def test_symlinked_destination_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target"
            outside = Path(directory) / "outside"
            target.mkdir()
            outside.mkdir()
            (target / "rules").symlink_to(outside, target_is_directory=True)
            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("refusing symlinked destination", result.stderr)

    def test_invalid_configuration_blocks_repeat_apply(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {"status": "complete", "evidence": {"mode": 7}}
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            before = snapshot_files(target)
            result = run_script(target, "--apply")
            self.assertEqual(result.returncode, 2)
            self.assertIn("configuration.evidence.mode", result.stderr)
            self.assertEqual(snapshot_files(target), before)

    def test_evidence_sources_must_be_urls_or_portable_relative_paths(self) -> None:
        invalid_sources = (
            "/workspace/private/project",
            r"C:\workspace\project",
            r"\\server\share\project",
            r"docs\conventions.md",
            r"https://docs.example.com/team\conventions.md",
            "file:///workspace/project",
            "https://[invalid",
        )
        for source in invalid_sources:
            with self.subTest(source=source), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                state_path = target / ".leecat" / "lc-rules.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["configuration"] = {
                    "status": "baseline",
                    "evidence": {
                        "mode": "existing",
                        "versions": {},
                        "sources": [source],
                    },
                }
                state_path.write_text(
                    f"{json.dumps(state, indent=2)}\n", encoding="utf-8"
                )
                before = snapshot_files(target)
                checked = run_script(target, "--check")
                self.assertEqual(checked.returncode, 2)
                self.assertIn("configuration.evidence.sources[0]", checked.stderr)
                self.assertEqual(snapshot_files(target), before)

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "baseline",
                "evidence": {
                    "mode": "existing",
                    "versions": {},
                    "sources": [
                        "docs/conventions.md",
                        "https://docs.example.com/framework/v1",
                    ],
                },
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 0, checked.stderr)

    def test_nonportable_state_paths_cannot_authorize_writes(self) -> None:
        invalid_names = ("/etc/passwd", "../outside.md", r"rules\RULES.md")
        for name in invalid_names:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                state_path = target / ".leecat" / "lc-rules.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["managedFiles"][name] = "0" * 64
                state_path.write_text(
                    f"{json.dumps(state, indent=2)}\n", encoding="utf-8"
                )
                before = snapshot_files(target)
                result = run_script(target, "--apply")
                self.assertEqual(result.returncode, 2)
                self.assertIn("portable relative path", result.stderr)
                self.assertEqual(snapshot_files(target), before)

    def test_incompatible_ownership_sets_cannot_authorize_writes(self) -> None:
        cases = ("managed-conflicting", "preserved-conflicting")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                router = target / "rules" / "RULES.md"
                router.write_text("# Project-edited router\n", encoding="utf-8")
                state_path = target / ".leecat" / "lc-rules.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                current_hash = hashlib.sha256(router.read_bytes()).hexdigest()
                state["conflictingFiles"]["rules/RULES.md"] = current_hash
                if case == "preserved-conflicting":
                    state["managedFiles"].pop("rules/RULES.md")
                    state["preservedFiles"].append("rules/RULES.md")
                state_path.write_text(
                    f"{json.dumps(state, indent=2)}\n", encoding="utf-8"
                )
                before = snapshot_files(target)
                applied = run_script(target, "--apply")
                self.assertEqual(applied.returncode, 2)
                self.assertIn("conflictingFiles must be disjoint", applied.stderr)
                self.assertEqual(snapshot_files(target), before)

    def test_unsupported_instruction_state_cannot_authorize_writes(self) -> None:
        unsupported_names = [".git/config", "rules/RULES.md"]
        for name in unsupported_names:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                destination = target / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                if not destination.exists():
                    destination.write_text("[safe]\n", encoding="utf-8")
                before = destination.read_bytes()
                router_before = (target / "rules" / "RULES.md").read_bytes()
                state_path = target / ".leecat" / "lc-rules.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["instructionFiles"] = [name]
                state_path.write_text(
                    f"{json.dumps(state, indent=2)}\n", encoding="utf-8"
                )

                result = run_script(target, "--apply")
                self.assertEqual(result.returncode, 2)
                self.assertIn("unsupported instruction file entry", result.stderr)
                self.assertEqual(destination.read_bytes(), before)
                self.assertEqual(
                    (target / "rules" / "RULES.md").read_bytes(), router_before
                )

    def test_complete_check_rejects_incidental_or_wrong_depth_links(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--apply").returncode, 0)
            custom_policy = target / "rules" / "git" / "custom" / "BRANCHING.md"
            custom_policy.parent.mkdir()
            custom_policy.write_text("# Custom policy\n", encoding="utf-8")
            state_path = target / ".leecat" / "lc-rules.json"
            state = json.loads(state_path.read_text(encoding="utf-8"))
            state["configuration"] = {
                "status": "baseline",
                "git": {
                    "strategy": "custom",
                    "policyFile": "rules/git/custom/BRANCHING.md",
                },
            }
            state_path.write_text(f"{json.dumps(state, indent=2)}\n", encoding="utf-8")
            checked = run_script(target, "--check")
            self.assertEqual(checked.returncode, 2)
            self.assertIn("does not actively reference", checked.stderr)

    def test_html_commented_routes_do_not_count_as_active(self) -> None:
        comment_cases = {
            "inline": "<!-- retired `BRANCHING.md` -->\n",
            "multiline": "<!--\nretired `BRANCHING.md`\n-->\n",
        }
        for name, router_content in comment_cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                git_router = target / "rules" / "git" / "RULES.md"
                git_router.parent.mkdir(parents=True)
                git_router.write_text(router_content, encoding="utf-8")
                self.assertEqual(run_script(target, "--apply").returncode, 0)
                policy = target / "rules" / "git" / "BRANCHING.md"
                policy.write_text("# Branch policy\n", encoding="utf-8")
                state_path = target / ".leecat" / "lc-rules.json"
                state = json.loads(state_path.read_text(encoding="utf-8"))
                state["configuration"] = {
                    "git": {
                        "strategy": "github-flow",
                        "policyFile": "rules/git/BRANCHING.md",
                    }
                }
                state_path.write_text(
                    f"{json.dumps(state, indent=2)}\n", encoding="utf-8"
                )

                checked = run_script(target, "--check")
                self.assertEqual(checked.returncode, 2)
                self.assertIn("does not actively reference", checked.stderr)

    def test_agent_all_and_gemini_are_tracked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            self.assertEqual(run_script(target, "--agent", "all", "--apply").returncode, 0)
            state = json.loads(
                (target / ".leecat" / "lc-rules.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                state["instructionFiles"],
                ["AGENTS.md", "CLAUDE.md", "GEMINI.md"],
            )
            self.assertEqual(run_script(target, "--agent", "gemini", "--apply").returncode, 0)

    def test_starter_routes_and_skill_references_resolve(self) -> None:
        skill_root = REPO_ROOT / "skills" / "lc-rules"
        starter = skill_root / "assets" / "starter"
        router = (starter / "rules" / "RULES.md").read_text(encoding="utf-8")
        router_targets = [
            match.group(1)
            for line in router.splitlines()
            if (match := re.search(r"\|\s*`([^`]+/RULES\.md)`\s*\|$", line))
        ]
        self.assertTrue(router_targets)
        for target in router_targets:
            with self.subTest(target=target):
                self.assertTrue((starter / "rules" / target).is_file())

        skill = (skill_root / "SKILL.md").read_text(encoding="utf-8")
        reference_targets = re.findall(r"\]\((references/[^)]+\.md)\)", skill)
        self.assertTrue(reference_targets)
        for target in reference_targets:
            with self.subTest(target=target):
                self.assertTrue((skill_root / target).is_file())

    def test_plugin_manifest_skill_and_ui_metadata_align(self) -> None:
        manifest = json.loads(
            (REPO_ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        script = SCRIPT.read_text(encoding="utf-8")
        match = re.search(r'^SKILL_VERSION = "([^"]+)"$', script, re.MULTILINE)
        self.assertIsNotNone(match)
        self.assertEqual(manifest["version"], match.group(1))
        self.assertEqual(manifest["skills"], "./skills/")
        skill = (REPO_ROOT / "skills" / "lc-rules" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertRegex(skill, r"(?m)^name: lc-rules$")
        openai = (
            REPO_ROOT / "skills" / "lc-rules" / "agents" / "openai.yaml"
        ).read_text(encoding="utf-8")
        display_name = re.search(r'(?m)^  display_name: "([^"]+)"$', openai)
        short_description = re.search(
            r'(?m)^  short_description: "([^"]+)"$', openai
        )
        self.assertIsNotNone(display_name)
        self.assertIsNotNone(short_description)
        self.assertEqual(
            manifest["interface"]["displayName"], display_name.group(1)
        )
        self.assertEqual(
            manifest["interface"]["shortDescription"],
            short_description.group(1),
        )


if __name__ == "__main__":
    unittest.main()
