---
name: lc-rules
description: Create or audit a project's routed rules/ tree and concise agent guidance without overwriting existing project instructions. Use when the user asks to initialize workspace rules, add rules/RULES.md, set up coding or QA conventions, connect AGENTS.md/CLAUDE.md/GEMINI.md to project rules, or check an existing lc-rules installation.
---

# LC Rules

Create a small rules router that lets agents load critical, code, QA, environment, and Git guidance only when relevant. Preserve existing project files and make every mutation previewable.

## Workflow

1. Resolve the project root. Prefer the Git root; otherwise use the user's explicit workspace path or current directory.
2. Inspect existing `rules/`, `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` files before changing anything.
3. Read [install-contract.md](references/install-contract.md).
4. Preview the deterministic starter changes:

```bash
python3 <skill-dir>/scripts/init_rules.py --target <project-root>
```

5. Review every `CREATE`, `UPDATE`, and `PRESERVE` line. Stop if the preview reports a conflict or targets the wrong root.
6. Apply the accepted starter setup:

```bash
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --apply
```

7. Inspect the project's stack, commands, and existing conventions. Add a focused `rules/code/PROJECT.md`, `rules/qa/PROJECT.md`, or a narrower router branch only when the repository has concrete project-specific guidance. Do not copy generic advice into those files.
8. Verify the installation:

```bash
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --check
```

## Agent guidance targets

The default `--agent auto` updates every existing supported instruction file. If none exists, it creates `AGENTS.md`.

Use a specific target only when the user requests it:

```bash
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --agent codex --apply
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --agent claude --apply
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --agent gemini --apply
python3 <skill-dir>/scripts/init_rules.py --target <project-root> --agent all --apply
```

## Safety

- Keep preview as the default. Pass `--apply` only after reviewing the target and changes.
- Preserve every existing rules file whose content differs from the starter template.
- Modify instruction files only inside the `lc-rules` marker block.
- Refuse malformed marker blocks and symlinked destinations.
- Never use a force-overwrite mode.
- Treat the generated starter as a baseline. Project-specific rules remain owned by the project.
