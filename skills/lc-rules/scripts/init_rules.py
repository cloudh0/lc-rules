#!/usr/bin/env python3
"""Preview and install the LC Rules starter without overwriting project files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from pathlib import PurePosixPath
from typing import Any, Iterable
from urllib.parse import urlsplit


SKILL_NAME = "lc-rules"
SKILL_VERSION = "0.2.0"
SCHEMA_VERSION = 2
START_MARKER = "<!-- lc-rules:start -->"
END_MARKER = "<!-- lc-rules:end -->"
GUIDANCE_BLOCK = """<!-- lc-rules:start -->
## LC Rules

Before working in this repository, read `rules/CRITICAL.md`, then use
`rules/RULES.md` to load only the rule branches relevant to the task.
Before any Git operation, read `rules/git/RULES.md`; before creating, switching,
merging, or deleting a branch, also read every branch policy it routes to.
<!-- lc-rules:end -->
"""
NESTED_GUIDANCE_TEXT = (
    "Before working in this project, use `rules/RULES.md` to load the shared "
    "workspace rules and the nearest project-specific branches.\n"
    "Before any Git operation, use that router to load the shared Git rules "
    "and every routed branch policy."
)
AGENT_FILES = {
    "codex": "AGENTS.md",
    "claude": "CLAUDE.md",
    "gemini": "GEMINI.md",
}
GIT_DOCUMENT_DEFAULTS = {
    "workflowFile": "rules/git/WORKFLOW.md",
    "workflowFileKo": "rules/git/WORKFLOW.ko.md",
    "policyFile": "rules/git/BRANCHING.md",
    "policyFileKo": "rules/git/BRANCHING.ko.md",
}
GIT_LANGUAGE_PAIRS = (
    ("workflowFile", "workflowFileKo"),
    ("policyFile", "policyFileKo"),
)
OWNED_STATE_KEYS = {
    "schemaVersion",
    "skill",
    "version",
    "managedFiles",
    "preservedFiles",
    "conflictingFiles",
    "acceptedFiles",
    "instructionFiles",
    "configuration",
}


class InstallError(RuntimeError):
    """Raised when a safe installation plan cannot be built."""


@dataclass(frozen=True)
class Change:
    path: Path
    action: str
    before: str | None
    after: str | None
    note: str | None = None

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
        with path.open(mode="r", encoding="utf-8", newline="") as handle:
            return handle.read()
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


def markdown_lines(existing: str, path: Path) -> Iterable[tuple[str, int, bool]]:
    fence_character: str | None = None
    fence_length = 0
    offset = 0
    for line in existing.splitlines(keepends=True):
        without_newline = line.rstrip("\r\n")
        quote_stripped = re.sub(r"^(?:[ ]{0,3}>[ ]?)+", "", without_newline)
        opening = re.match(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$", quote_stripped)

        if fence_character is not None:
            closing = re.match(
                rf"^[ ]{{0,3}}{re.escape(fence_character)}{{{fence_length},}}[ \t]*$",
                quote_stripped,
            )
            if closing:
                fence_character = None
                fence_length = 0
            yield line, offset, True
        elif opening:
            delimiter = opening.group(1)
            fence_character = delimiter[0]
            fence_length = len(delimiter)
            yield line, offset, True
        else:
            indented_code = line.startswith("    ") or line.startswith("\t")
            yield line, offset, indented_code
        offset += len(line)

    if fence_character is not None:
        raise InstallError(f"unterminated Markdown fence: {path}")


def active_marker_positions(existing: str, marker: str, path: Path) -> list[int]:
    positions: list[int] = []
    for line, offset, is_code in markdown_lines(existing, path):
        if not is_code and line.strip() == marker:
            positions.append(offset + line.index(marker))
    return positions


def marker_bounds(existing: str, path: Path) -> tuple[int, int] | None:
    starts = active_marker_positions(existing, START_MARKER, path)
    ends = active_marker_positions(existing, END_MARKER, path)
    start_count = len(starts)
    end_count = len(ends)
    if (start_count, end_count) == (0, 0):
        return None
    if (start_count, end_count) != (1, 1):
        raise InstallError(f"malformed LC Rules marker block: {path}")

    start = starts[0]
    end = ends[0]
    if end < start:
        raise InstallError(f"malformed LC Rules marker order: {path}")
    end += len(END_MARKER)
    return start, end


def render_guidance(existing: str, path: Path) -> str:
    bounds = marker_bounds(existing, path)
    if bounds is None:
        separator = "" if not existing or existing.endswith("\n\n") else (
            "\n" if existing.endswith("\n") else "\n\n"
        )
        return f"{existing}{separator}{GUIDANCE_BLOCK}"

    start, end = bounds
    suffix = existing[end:]
    if suffix and not suffix.startswith(("\n", "\r\n")):
        suffix = f"\n{suffix}"
    return f"{existing[:start]}{GUIDANCE_BLOCK.rstrip()}{suffix}"


def referenced_markdown_paths(content: str, document: Path) -> list[str]:
    references: list[str] = []
    inside_html_comment = False
    for line, _offset, is_code in markdown_lines(content, document):
        if is_code and not inside_html_comment:
            continue

        visible_parts: list[str] = []
        cursor = 0
        while cursor < len(line):
            if inside_html_comment:
                comment_end = line.find("-->", cursor)
                if comment_end == -1:
                    cursor = len(line)
                    continue
                inside_html_comment = False
                cursor = comment_end + len("-->")
                continue

            comment_start = line.find("<!--", cursor)
            if comment_start == -1:
                visible_parts.append(line[cursor:])
                break
            visible_parts.append(line[cursor:comment_start])
            inside_html_comment = True
            cursor = comment_start + len("<!--")

        if is_code:
            continue
        visible_line = "".join(visible_parts)
        references.extend(
            token
            for token in re.findall(r"`([^`\r\n]+)`", visible_line)
            if "/" in token or token.endswith(".md")
        )
        references.extend(
            target
            for target in re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", visible_line)
            if not re.match(r"^[a-z][a-z0-9+.-]*://", target, re.IGNORECASE)
        )
    return references


def references_path(content: str, document: Path, expected: Path) -> bool:
    expected_resolved = expected.resolve()
    for reference in referenced_markdown_paths(content, document):
        candidate = Path(reference)
        if candidate.is_absolute():
            continue
        if (document.parent / candidate).resolve() == expected_resolved:
            return True
    return False


def validate_relative_name(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise InstallError(f"{field} must be a non-empty relative path")
    candidate = PurePosixPath(value)
    if (
        value == "."
        or "\\" in value
        or ":" in candidate.parts[0]
        or candidate.is_absolute()
        or any(part in {"", ".", ".."} for part in candidate.parts)
        or candidate.as_posix() != value
    ):
        raise InstallError(f"{field} must be a portable relative path: {value!r}")
    return value


def validate_string_list(value: Any, field: str, *, paths: bool = False) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise InstallError(f"{field} must be an array of strings")
    if len(value) != len(set(value)):
        raise InstallError(f"{field} must not contain duplicates")
    if paths:
        for index, item in enumerate(value):
            validate_relative_name(item, f"{field}[{index}]")
    return value


def validate_sha256(value: Any, field: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise InstallError(f"{field} must be a lowercase SHA-256 digest")
    return value


def validate_evidence_source(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise InstallError(f"{field} must be a non-empty source reference")
    if "\\" in value:
        raise InstallError(
            f"{field} must be an HTTP(S) URL or portable relative path"
        )
    if re.match(r"^[a-z][a-z0-9+.-]*://", value, re.IGNORECASE):
        try:
            parsed = urlsplit(value)
        except ValueError as exc:
            raise InstallError(f"{field} must be a valid HTTP(S) URL") from exc
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise InstallError(
                f"{field} must be an HTTP(S) URL or portable relative path"
            )
        return value
    validate_relative_name(value, field)
    return value


def validate_owned_state(data: Any, path: Path) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise InstallError(f"LC Rules state must be an object: {path}")
    if data.get("skill") != SKILL_NAME:
        raise InstallError(f"state file is not owned by {SKILL_NAME}: {path}")
    schema_version = data.get("schemaVersion", 1)
    if not isinstance(schema_version, int):
        raise InstallError(f"schemaVersion must be an integer: {path}")
    if schema_version > SCHEMA_VERSION:
        raise InstallError(
            f"unsupported future schemaVersion {schema_version}: {path}"
        )
    if "version" in data and not isinstance(data["version"], str):
        raise InstallError(f"version must be a string: {path}")

    managed = data.get("managedFiles", {})
    if not isinstance(managed, dict):
        raise InstallError(f"managedFiles must be an object: {path}")
    for name, digest in managed.items():
        validate_relative_name(name, "managedFiles key")
        validate_sha256(digest, f"managedFiles[{name!r}]")

    if "preservedFiles" in data:
        validate_string_list(data["preservedFiles"], "preservedFiles", paths=True)
    if "instructionFiles" in data:
        instruction_files = validate_string_list(
            data["instructionFiles"], "instructionFiles", paths=True
        )
        supported_instructions = set(AGENT_FILES.values())
        for name in instruction_files:
            if name not in supported_instructions:
                raise InstallError(f"unsupported instruction file entry: {name!r}")
    conflicts = data.get("conflictingFiles", {})
    if isinstance(conflicts, list):
        validate_string_list(conflicts, "conflictingFiles", paths=True)
    elif isinstance(conflicts, dict):
        for name, digest in conflicts.items():
            validate_relative_name(name, "conflictingFiles key")
            validate_sha256(digest, f"conflictingFiles[{name!r}]")
    else:
        raise InstallError(f"conflictingFiles must be an object: {path}")

    accepted = data.get("acceptedFiles", {})
    if not isinstance(accepted, dict):
        raise InstallError(f"acceptedFiles must be an object: {path}")
    for name, digest in accepted.items():
        validate_relative_name(name, "acceptedFiles key")
        validate_sha256(digest, f"acceptedFiles[{name!r}]")
    managed_names = set(managed)
    preserved_names = set(data.get("preservedFiles", []))
    conflicting_names = (
        set(conflicts) if isinstance(conflicts, (dict, list)) else set()
    )
    accepted_names = set(accepted)
    if managed_names & preserved_names:
        raise InstallError("managedFiles and preservedFiles must be disjoint")
    if conflicting_names & (managed_names | preserved_names):
        raise InstallError(
            "conflictingFiles must be disjoint from managedFiles and preservedFiles"
        )
    if accepted_names - preserved_names:
        raise InstallError("acceptedFiles entries must also be preservedFiles")
    if accepted_names & (managed_names | conflicting_names):
        raise InstallError(
            "acceptedFiles must be disjoint from managedFiles and conflictingFiles"
        )
    if not isinstance(data.get("configuration", {}), dict):
        raise InstallError(f"LC Rules configuration must be an object: {path}")
    return data


def load_owned_state(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise InstallError(f"invalid LC Rules state file: {path}") from exc
    return validate_owned_state(data, path)


def build_plan(
    root: Path,
    agent: str,
    script_path: Path,
    accepted_preserved: dict[str, str] | None = None,
) -> list[Change]:
    template_root = script_path.parent.parent / "assets" / "starter"
    if not template_root.is_dir():
        raise InstallError(f"starter assets not found: {template_root}")

    state_path = root / ".leecat" / "lc-rules.json"
    assert_safe_path(root, state_path)
    existing_owned_state = load_owned_state(state_path)
    previous_managed = (
        existing_owned_state.get("managedFiles", {})
        if existing_owned_state is not None
        else {}
    )
    previous_conflicting_raw = (
        existing_owned_state.get("conflictingFiles", {})
        if existing_owned_state is not None
        else {}
    )
    previous_conflicting = (
        previous_conflicting_raw
        if isinstance(previous_conflicting_raw, dict)
        else {
            name: previous_managed[name]
            for name in previous_conflicting_raw
            if name in previous_managed
        }
    )
    previous_owned_hashes = {**previous_managed, **previous_conflicting}
    accepted_preserved = accepted_preserved or {}
    unused_acceptances = set(accepted_preserved)

    changes: list[Change] = []
    managed_files: dict[str, str] = {}
    preserved_files: list[str] = []
    conflicting_files: dict[str, str] = {}
    accepted_files = dict(
        existing_owned_state.get("acceptedFiles", {})
        if existing_owned_state is not None
        else {}
    )
    previous_preserved = set(
        existing_owned_state.get("preservedFiles", [])
        if existing_owned_state is not None
        else []
    )
    project_owned = previous_preserved | set(accepted_files)

    for source in template_files(template_root):
        relative = source.relative_to(template_root)
        destination = root / relative
        assert_safe_path(root, destination)
        expected = read_text(source)
        name = relative.as_posix()
        if destination.exists():
            existing = read_text(destination)
            existing_hash = sha256_text(existing)
            if name in project_owned:
                if name in accepted_preserved:
                    accepted_hash = accepted_preserved[name]
                    if (
                        accepted_files.get(name) != accepted_hash
                        or existing_hash != accepted_hash
                    ):
                        raise InstallError(
                            f"acceptance does not match the released file {name}"
                        )
                    unused_acceptances.discard(name)
                changes.append(Change(destination, "PRESERVE", existing, None))
                preserved_files.append(name)
            elif existing == expected:
                changes.append(Change(destination, "UNCHANGED", existing, existing))
                managed_files[name] = sha256_text(expected)
            elif previous_owned_hashes.get(name) == existing_hash:
                changes.append(Change(destination, "UPDATE", existing, expected))
                managed_files[name] = sha256_text(expected)
            elif name in previous_owned_hashes and name in accepted_preserved:
                accepted_hash = accepted_preserved[name]
                if accepted_hash != existing_hash:
                    raise InstallError(
                        f"accepted hash no longer matches {name}: "
                        f"expected {accepted_hash}, found {existing_hash}"
                    )
                unused_acceptances.discard(name)
                changes.append(
                    Change(
                        destination,
                        "RELEASE",
                        existing,
                        None,
                        note=f"sha256={existing_hash}",
                    )
                )
                preserved_files.append(name)
                accepted_files[name] = existing_hash
            else:
                if name in previous_owned_hashes:
                    changes.append(
                        Change(
                            destination,
                            "CONFLICT",
                            existing,
                            None,
                            note=f"sha256={existing_hash}",
                        )
                    )
                    conflicting_files[name] = previous_owned_hashes[name]
                else:
                    changes.append(Change(destination, "PRESERVE", existing, None))
                    preserved_files.append(name)
        else:
            if name in project_owned:
                raise InstallError(
                    f"project-owned starter file is missing: {name}; "
                    "restore or recreate it before applying LC Rules"
                )
            else:
                changes.append(Change(destination, "CREATE", None, expected))
                managed_files[name] = sha256_text(expected)

    if unused_acceptances:
        raise InstallError(
            "acceptance does not match a drifted managed file: "
            + ", ".join(sorted(unused_acceptances))
        )

    selected_instruction_names = {
        relative_name(root, destination)
        for destination in select_agent_paths(root, agent)
    }
    if agent == "auto":
        instruction_names = set(
            existing_owned_state.get("instructionFiles", [])
            if existing_owned_state is not None
            else []
        )
        instruction_names.update(selected_instruction_names)
    else:
        instruction_names = selected_instruction_names
    for name in sorted(instruction_names):
        destination = root / name
        assert_safe_path(root, destination)
        existing = read_text(destination) if destination.exists() else ""
        rendered = render_guidance(existing, destination)
        action = "UNCHANGED" if rendered == existing else ("UPDATE" if destination.exists() else "CREATE")
        changes.append(Change(destination, action, existing if destination.exists() else None, rendered))

    configuration = (
        existing_owned_state.get("configuration", {})
        if existing_owned_state is not None
        else {}
    )
    validate_configuration_schema(configuration)
    passthrough = {
        key: value
        for key, value in (existing_owned_state or {}).items()
        if key not in OWNED_STATE_KEYS
    }
    state = {
        **passthrough,
        "schemaVersion": SCHEMA_VERSION,
        "skill": SKILL_NAME,
        "version": SKILL_VERSION,
        "managedFiles": dict(sorted(managed_files.items())),
        "preservedFiles": sorted(preserved_files),
        "conflictingFiles": dict(sorted(conflicting_files.items())),
        "acceptedFiles": dict(sorted(accepted_files.items())),
        "instructionFiles": sorted(instruction_names),
        "configuration": configuration,
    }
    rendered_state = f"{json.dumps(state, indent=2, ensure_ascii=False)}\n"
    existing_state = read_text(state_path) if state_path.exists() else None
    state_action = "UNCHANGED" if existing_state == rendered_state else (
        "UPDATE" if state_path.exists() else "CREATE"
    )
    changes.append(Change(state_path, state_action, existing_state, rendered_state))
    destinations = [change.path for change in changes]
    if len(destinations) != len(set(destinations)):
        duplicates = sorted(
            relative_name(root, path)
            for path in set(destinations)
            if destinations.count(path) > 1
        )
        raise InstallError(
            "installation plan contains duplicate destinations: "
            + ", ".join(duplicates)
        )
    return changes


def print_plan(root: Path, changes: list[Change]) -> None:
    print(f"Target: {root}")
    for change in changes:
        note = f"  {change.note}" if change.note else ""
        print(f"{change.action:9} {relative_name(root, change.path)}{note}")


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
                newline="",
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


def check_installation(root: Path, script_path: Path) -> int:
    state_path = root / ".leecat" / "lc-rules.json"
    try:
        assert_safe_path(root, state_path)
        state = load_owned_state(state_path)
        if state is None:
            raise InstallError(f"LC Rules state file not found: {state_path}")
        required_state_fields = {
            "schemaVersion",
            "skill",
            "version",
            "managedFiles",
            "preservedFiles",
            "conflictingFiles",
            "acceptedFiles",
            "instructionFiles",
            "configuration",
        }
        missing_fields = sorted(required_state_fields - state.keys())
        if missing_fields:
            raise InstallError(
                "state is missing required fields: " + ", ".join(missing_fields)
            )
        if state["schemaVersion"] != SCHEMA_VERSION:
            raise InstallError(
                f"stale schemaVersion {state['schemaVersion']}; "
                f"expected {SCHEMA_VERSION}"
            )
        if state.get("version") != SKILL_VERSION:
            raise InstallError(
                f"stale LC Rules state version {state.get('version')!r}; "
                f"expected {SKILL_VERSION}"
            )
        if state["conflictingFiles"]:
            raise InstallError(
                "managed-file conflicts require review: "
                + ", ".join(sorted(state["conflictingFiles"]))
            )

        template_root = script_path.parent.parent / "assets" / "starter"
        expected_starter = {
            source.relative_to(template_root).as_posix()
            for source in template_files(template_root)
        }
        managed_names = set(state["managedFiles"])
        preserved_names = set(state["preservedFiles"])
        conflicting_names = set(state["conflictingFiles"])
        if managed_names & preserved_names:
            raise InstallError("managedFiles and preservedFiles must be disjoint")
        actual_inventory = managed_names | preserved_names | conflicting_names
        if actual_inventory != expected_starter:
            missing = sorted(expected_starter - actual_inventory)
            extra = sorted(actual_inventory - expected_starter)
            detail = []
            if missing:
                detail.append("missing " + ", ".join(missing))
            if extra:
                detail.append("unknown " + ", ".join(extra))
            raise InstallError("starter inventory mismatch: " + "; ".join(detail))

        required = [root / "rules" / "CRITICAL.md", root / "rules" / "RULES.md"]
        for path in required:
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"required rules file not found: {path}")

        for name, expected_hash in state.get("managedFiles", {}).items():
            path = root / name
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"managed rules file not found: {path}")
            actual_hash = sha256_text(read_text(path))
            if actual_hash != expected_hash:
                raise InstallError(f"managed rules file has drifted: {path}")

        for name in state["preservedFiles"]:
            path = root / name
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"preserved project file not found: {path}")

        if not state["instructionFiles"]:
            raise InstallError("instructionFiles must contain at least one agent entry point")
        for name in state["instructionFiles"]:
            path = root / name
            assert_safe_path(root, path)
            if not path.is_file():
                raise InstallError(f"instruction file not found: {path}")
            content = read_text(path)
            bounds = marker_bounds(content, path)
            if bounds is None:
                raise InstallError(f"LC Rules guidance marker missing: {path}")
            marker_content = content[bounds[0]:bounds[1]].replace("\r\n", "\n")
            expected_guidance = GUIDANCE_BLOCK.rstrip("\n")
            if marker_content != expected_guidance:
                raise InstallError(f"LC Rules guidance block has drifted: {path}")

        configuration = state.get("configuration", {})
        check_configuration(root, configuration)
    except (InstallError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    status = configuration.get("status", "baseline")
    label = "COMPLETE" if status == "complete" else "BASELINE_READY"
    print(f"{label}: LC Rules {state['version']} is installed in {root}")
    return 0


def configured_path(root: Path, value: Any, field: str) -> Path:
    name = validate_relative_name(value, field)
    path = root / name
    assert_safe_path(root, path)
    return path


def validate_configuration_schema(configuration: dict[str, Any]) -> None:
    status = configuration.get("status", "baseline")
    if status not in {"baseline", "complete"}:
        raise InstallError("configuration.status must be 'baseline' or 'complete'")

    evidence = configuration.get("evidence")
    if evidence is not None and not isinstance(evidence, dict):
        raise InstallError("configuration.evidence must be an object")
    if isinstance(evidence, dict):
        mode = evidence.get("mode")
        if mode is not None and mode not in {"existing", "greenfield", "reference"}:
            raise InstallError(
                "configuration.evidence.mode must be existing, greenfield, or reference"
            )
        versions = evidence.get("versions", {})
        if (
            not isinstance(versions, dict)
            or not all(
                isinstance(name, str) and isinstance(version, str)
                for name, version in versions.items()
            )
        ):
            raise InstallError(
                "configuration.evidence.versions must be an object of strings"
            )
        sources = evidence.get("sources", [])
        if not isinstance(sources, list):
            raise InstallError(
                "configuration.evidence.sources must be an array of non-empty strings"
            )
        for index, source in enumerate(sources):
            validate_evidence_source(
                source, f"configuration.evidence.sources[{index}]"
            )
        researched_at = evidence.get("researchedAt")
        if researched_at is not None:
            if not isinstance(researched_at, str):
                raise InstallError(
                    "configuration.evidence.researchedAt must be YYYY-MM-DD"
                )
            try:
                date.fromisoformat(researched_at)
            except ValueError as exc:
                raise InstallError(
                    "configuration.evidence.researchedAt must be YYYY-MM-DD"
                ) from exc
        reference_project = evidence.get("referenceProject")
        if reference_project is not None:
            validate_relative_name(
                reference_project, "configuration.evidence.referenceProject"
            )

    git_config = configuration.get("git")
    if git_config is not None:
        if not isinstance(git_config, dict):
            raise InstallError("configuration.git must be an object")
        strategy = git_config.get("strategy")
        if not isinstance(strategy, str) or not strategy:
            raise InstallError("configuration.git.strategy must be a non-empty string")
        configured_git_paths = []
        for key in GIT_DOCUMENT_DEFAULTS:
            if key in git_config:
                configured_git_paths.append(
                    validate_relative_name(
                        git_config[key],
                        f"configuration.git.{key}",
                    )
                )
        if len(configured_git_paths) != len(set(configured_git_paths)):
            raise InstallError(
                "configuration.git document paths must be distinct"
            )

    projects = configuration.get("projects", [])
    if not isinstance(projects, list):
        raise InstallError("configuration.projects must be an array")
    for index, project in enumerate(projects):
        field = f"configuration.projects[{index}]"
        if not isinstance(project, dict):
            raise InstallError(f"{field} must be an object")
        validate_relative_name(project.get("path"), f"{field}.path")
        validate_relative_name(project.get("router"), f"{field}.router")
        validate_relative_name(project.get("parentRouter"), f"{field}.parentRouter")
        validate_string_list(
            project.get("instructionFiles", []),
            f"{field}.instructionFiles",
            paths=True,
        )

    if status == "complete":
        if not isinstance(evidence, dict) or evidence.get("mode") not in {
            "existing",
            "greenfield",
            "reference",
        }:
            raise InstallError(
                "complete configuration requires configuration.evidence.mode"
            )
        if not evidence.get("researchedAt"):
            raise InstallError(
                "complete configuration requires configuration.evidence.researchedAt"
            )
        if git_config is None:
            raise InstallError("complete configuration requires configuration.git")
        missing_git_documents = [
            key for key in GIT_DOCUMENT_DEFAULTS if not git_config.get(key)
        ]
        if missing_git_documents:
            raise InstallError(
                "complete configuration requires bilingual Git documents: "
                + ", ".join(missing_git_documents)
            )
        if "projects" not in configuration:
            raise InstallError(
                "complete configuration requires an explicit configuration.projects inventory"
            )


def check_configuration(root: Path, configuration: dict[str, Any]) -> None:
    validate_configuration_schema(configuration)
    status = configuration.get("status", "baseline")
    git_config = configuration.get("git")
    if git_config is not None:
        git_router = root / "rules" / "git" / "RULES.md"
        assert_safe_path(root, git_router)
        document_keys = {
            key for key in GIT_DOCUMENT_DEFAULTS if key in git_config
        }
        if status == "complete":
            document_keys = set(GIT_DOCUMENT_DEFAULTS)

        documents: dict[str, Path] = {}
        router_content = read_text(git_router) if git_router.is_file() else ""
        for key in document_keys:
            document = configured_path(
                root,
                git_config.get(key, GIT_DOCUMENT_DEFAULTS[key]),
                f"configuration.git.{key}",
            )
            documents[key] = document
            if not document.is_file():
                raise InstallError(f"configured Git document not found: {document}")
            if not references_path(router_content, git_router, document):
                raise InstallError(
                    f"Git router does not actively reference {document}: {git_router}"
                )

        if status == "complete":
            for key, document in documents.items():
                content = read_text(document)
                if re.search(r"\{\{[^{}\r\n]+\}\}", content):
                    raise InstallError(
                        f"configured Git document contains template tokens: {document}"
                    )
                if len(content.splitlines()) > 500:
                    raise InstallError(
                        f"configured Git document line limit exceeded: {document}"
                    )
            for english_key, korean_key in GIT_LANGUAGE_PAIRS:
                english = documents[english_key]
                korean = documents[korean_key]
                if not references_path(read_text(english), english, korean):
                    raise InstallError(
                        f"English Git document does not link its Korean companion: {english}"
                    )
                if not references_path(read_text(korean), korean, english):
                    raise InstallError(
                        f"Korean Git document does not link its English companion: {korean}"
                    )

    for index, project in enumerate(configuration.get("projects", [])):
        field = f"configuration.projects[{index}]"
        project_root = configured_path(root, project["path"], f"{field}.path")
        router = configured_path(root, project["router"], f"{field}.router")
        parent_router = configured_path(
            root, project["parentRouter"], f"{field}.parentRouter"
        )
        if not project_root.is_dir():
            raise InstallError(f"configured project path not found: {project_root}")
        if router != project_root / "rules" / "RULES.md":
            raise InstallError(
                f"{field}.router must be <project>/rules/RULES.md"
            )
        try:
            router.relative_to(project_root)
        except ValueError as exc:
            raise InstallError(f"{field}.router must be inside the project path") from exc
        if parent_router.name != "RULES.md" or parent_router.parent.name != "rules":
            raise InstallError(f"{field}.parentRouter must be a rules/RULES.md")
        parent_workspace = parent_router.parent.parent
        try:
            project_root.relative_to(parent_workspace)
        except ValueError as exc:
            raise InstallError(
                f"{field}.parentRouter must belong to an ancestor workspace"
            ) from exc
        try:
            parent_router.relative_to(project_root)
        except ValueError:
            pass
        else:
            raise InstallError(f"{field}.parentRouter must be outside the nested project")
        parent_critical = parent_router.with_name("CRITICAL.md")
        if (
            not router.is_file()
            or not parent_router.is_file()
            or not parent_critical.is_file()
        ):
            raise InstallError(f"configured project router not found: {router}")
        router_content = read_text(router)
        if not references_path(router_content, router, parent_router):
            raise InstallError(
                f"nested router does not actively reference {parent_router}: {router}"
            )
        if not references_path(router_content, router, parent_critical):
            raise InstallError(
                f"nested router does not actively reference {parent_critical}: {router}"
            )
        instructions = validate_string_list(
            project.get("instructionFiles", []),
            f"{field}.instructionFiles",
            paths=True,
        )
        for name in instructions:
            instruction = configured_path(root, name, f"{field}.instructionFiles")
            if instruction.parent != project_root or instruction.name not in AGENT_FILES.values():
                raise InstallError(
                    f"configured nested instruction must be a supported file at project root: "
                    f"{instruction}"
                )
            if not instruction.is_file():
                raise InstallError(f"configured instruction file not found: {instruction}")
            instruction_content = read_text(instruction)
            bounds = marker_bounds(instruction_content, instruction)
            if bounds is None:
                raise InstallError(f"LC Rules guidance marker missing: {instruction}")
            marker_content = instruction_content[bounds[0]:bounds[1]].replace(
                "\r\n", "\n"
            )
            if NESTED_GUIDANCE_TEXT not in marker_content or not references_path(
                marker_content, instruction, router
            ):
                raise InstallError(
                    f"nested guidance does not select its local router: {instruction}"
                )


def parse_acceptance_specs(values: list[str]) -> dict[str, str]:
    accepted: dict[str, str] = {}
    for value in values:
        if "=" not in value:
            raise InstallError(
                "--accept-preserved requires <relative-path>=<observed-sha256>"
            )
        name, digest = value.rsplit("=", 1)
        validate_relative_name(name, "--accept-preserved path")
        validate_sha256(digest, f"--accept-preserved {name}")
        if name in accepted:
            raise InstallError(f"duplicate --accept-preserved path: {name}")
        accepted[name] = digest
    return accepted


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
    parser.add_argument(
        "--accept-preserved",
        action="append",
        default=[],
        metavar="PATH=SHA256",
        help="Accept one drifted managed file using the hash printed by its conflict preview.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.target.exists() or not args.target.is_dir():
        print(f"ERROR: target directory not found: {args.target}", file=sys.stderr)
        return 2

    root = args.target.resolve()
    if args.check:
        if args.accept_preserved:
            print(
                "ERROR: --accept-preserved cannot be combined with --check",
                file=sys.stderr,
            )
            return 2
        return check_installation(root, Path(__file__).resolve())

    try:
        accepted_preserved = parse_acceptance_specs(args.accept_preserved)
        changes = build_plan(
            root,
            args.agent,
            Path(__file__).resolve(),
            accepted_preserved=accepted_preserved,
        )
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
