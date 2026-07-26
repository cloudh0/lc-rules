#!/usr/bin/env python3
"""Preview and install the LC Rules starter without overwriting project files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


SKILL_NAME = "lc-rules"
SKILL_VERSION = "0.1.0"
START_MARKER = "<!-- lc-rules:start -->"
END_MARKER = "<!-- lc-rules:end -->"
GUIDANCE_BLOCK = """<!-- lc-rules:start -->
## LC Rules

Before working in this repository, read `rules/CRITICAL.md`, then use
`rules/RULES.md` to load only the rule branches relevant to the task.
<!-- lc-rules:end -->
"""
AGENT_FILES = {
    "codex": "AGENTS.md",
    "claude": "CLAUDE.md",
    "gemini": "GEMINI.md",
}


class InstallError(RuntimeError):
    """Raised when a safe installation plan cannot be built."""


@dataclass(frozen=True)
class Change:
    path: Path
    action: str
    before: str | None
    after: str | None

    @property
    def writes(self) -> bool:
        return self.action in {"CREATE", "UPDATE"}


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def relative_name(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


def assert_safe_path(root: Path, path: Path) -> None:
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise InstallError(f"destination escapes target root: {path}") from exc

    current = path
    while current != root:
        if current.is_symlink():
            raise InstallError(f"refusing symlinked destination: {path}")
        current = current.parent


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise InstallError(f"expected UTF-8 text file: {path}") from exc


def template_files(template_root: Path) -> Iterable[Path]:
    return sorted(path for path in template_root.rglob("*") if path.is_file())


def select_agent_paths(root: Path, agent: str) -> list[Path]:
    if agent == "all":
        names = list(AGENT_FILES.values())
    elif agent == "auto":
        names = [name for name in AGENT_FILES.values() if (root / name).exists()]
        if not names:
            names = [AGENT_FILES["codex"]]
    else:
        names = [AGENT_FILES[agent]]
    return [root / name for name in names]


def render_guidance(existing: str, path: Path) -> str:
    start_count = existing.count(START_MARKER)
    end_count = existing.count(END_MARKER)
    if (start_count, end_count) == (0, 0):
        prefix = existing.rstrip()
        return f"{prefix}\n\n{GUIDANCE_BLOCK}" if prefix else GUIDANCE_BLOCK
    if (start_count, end_count) != (1, 1):
        raise InstallError(f"malformed LC Rules marker block: {path}")

    start = existing.index(START_MARKER)
    end = existing.index(END_MARKER)
    if end < start:
        raise InstallError(f"malformed LC Rules marker order: {path}")
    end += len(END_MARKER)

    suffix = existing[end:]
    if suffix and not suffix.startswith("\n"):
        suffix = f"\n{suffix}"
    return f"{existing[:start]}{GUIDANCE_BLOCK.rstrip()}{suffix}"


def load_owned_state(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise InstallError(f"invalid LC Rules state file: {path}") from exc
    if data.get("skill") != SKILL_NAME:
        raise InstallError(f"state file is not owned by {SKILL_NAME}: {path}")
    return data


def build_plan(root: Path, agent: str, script_path: Path) -> list[Change]:
    template_root = script_path.parent.parent / "assets" / "starter"
    if not template_root.is_dir():
        raise InstallError(f"starter assets not found: {template_root}")

    changes: list[Change] = []
    managed_files: dict[str, str] = {}
    preserved_files: list[str] = []

    for source in template_files(template_root):
        relative = source.relative_to(template_root)
        destination = root / relative
        assert_safe_path(root, destination)
        expected = read_text(source)
        name = relative.as_posix()
        if destination.exists():
            existing = read_text(destination)
            if existing == expected:
                changes.append(Change(destination, "UNCHANGED", existing, existing))
                managed_files[name] = sha256_text(expected)
            else:
                changes.append(Change(destination, "PRESERVE", existing, None))
                preserved_files.append(name)
        else:
            changes.append(Change(destination, "CREATE", None, expected))
            managed_files[name] = sha256_text(expected)

    instruction_files: list[str] = []
    for destination in select_agent_paths(root, agent):
        assert_safe_path(root, destination)
        existing = read_text(destination) if destination.exists() else ""
        rendered = render_guidance(existing, destination)
        action = "UNCHANGED" if rendered == existing else ("UPDATE" if destination.exists() else "CREATE")
        changes.append(Change(destination, action, existing if destination.exists() else None, rendered))
        instruction_files.append(relative_name(root, destination))

    state_path = root / ".leecat" / "lc-rules.json"
    assert_safe_path(root, state_path)
    load_owned_state(state_path)
    state = {
        "schemaVersion": 1,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "managedFiles": dict(sorted(managed_files.items())),
        "preservedFiles": sorted(preserved_files),
        "instructionFiles": sorted(instruction_files),
    }
    rendered_state = f"{json.dumps(state, indent=2, ensure_ascii=False)}\n"
    existing_state = read_text(state_path) if state_path.exists() else None
    state_action = "UNCHANGED" if existing_state == rendered_state else (
        "UPDATE" if state_path.exists() else "CREATE"
    )
    changes.append(Change(state_path, state_action, existing_state, rendered_state))
    return changes


def print_plan(root: Path, changes: list[Change]) -> None:
    print(f"Target: {root}")
    for change in changes:
        print(f"{change.action:9} {relative_name(root, change.path)}")


def apply_plan(root: Path, changes: list[Change]) -> int:
    write_changes = [change for change in changes if change.writes]
    staged: list[tuple[Path, Path, int]] = []
    try:
        for change in write_changes:
            assert change.after is not None
            change.path.parent.mkdir(parents=True, exist_ok=True)
            mode = change.path.stat().st_mode & 0o777 if change.path.exists() else 0o644
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=change.path.parent,
                prefix=f".{change.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as handle:
                handle.write(change.after)
                staged_path = Path(handle.name)
            os.chmod(staged_path, mode)
            staged.append((staged_path, change.path, mode))

        for staged_path, destination, _mode in staged:
            os.replace(staged_path, destination)
        return len(write_changes)
    finally:
        for staged_path, _destination, _mode in staged:
            if staged_path.exists():
                staged_path.unlink()


def check_installation(root: Path) -> int:
    state_path = root / ".leecat" / "lc-rules.json"
    try:
        assert_safe_path(root, state_path)
        state = load_owned_state(state_path)
        if state is None:
            raise InstallError(f"LC Rules state file not found: {state_path}")

        required = [root / "rules" / "CRITICAL.md", root / "rules" / "RULES.md"]
        for path in required:
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"required rules file not found: {path}")

        for name in state.get("managedFiles", {}):
            path = root / name
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"managed rules file not found: {path}")

        for name in state.get("instructionFiles", []):
            path = root / name
            assert_safe_path(root, path)
            content = read_text(path)
            if content.count(START_MARKER) != 1 or content.count(END_MARKER) != 1:
                raise InstallError(f"LC Rules guidance marker missing or malformed: {path}")
    except InstallError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"OK: LC Rules {state['version']} is installed in {root}")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Preview or install the LC Rules starter without overwriting existing rules."
    )
    parser.add_argument(
        "--target",
        type=Path,
        default=Path.cwd(),
        help="Project root to inspect (default: current directory).",
    )
    parser.add_argument(
        "--agent",
        choices=["auto", "codex", "claude", "gemini", "all"],
        default="auto",
        help="Instruction file target (default: update existing files, otherwise AGENTS.md).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Apply the previewed changes.")
    mode.add_argument("--check", action="store_true", help="Validate an existing installation.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.target.exists() or not args.target.is_dir():
        print(f"ERROR: target directory not found: {args.target}", file=sys.stderr)
        return 2

    root = args.target.resolve()
    if args.check:
        return check_installation(root)

    try:
        changes = build_plan(root, args.agent, Path(__file__).resolve())
        print_plan(root, changes)
        if not args.apply:
            print("Preview only. Review the plan, then rerun with --apply.")
            return 0
        count = apply_plan(root, changes)
    except (InstallError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"Applied {count} file change(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
