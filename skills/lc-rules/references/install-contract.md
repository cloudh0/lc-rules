# Installation contract

Use the bundled initializer as a previewable baseline generator, not as a package manager for user-owned rules.

## Ownership

- LC Rules owns `.leecat/lc-rules.json`, the text between its instruction markers,
  and unmodified starter files recorded under `managedFiles`.
- A newly created starter rule file is recorded with its template hash.
- An untouched managed starter file may be upgraded only when its current hash matches the
  previously recorded hash.
- An existing rule file with different content is project-owned and must be preserved.
- A changed formerly managed file is a conflict until it is updated to the new baseline or
  explicitly accepted with
  `--accept-preserved <relative-path>=<previewed-sha256>`. A release is path- and
  hash-bound, shown as `RELEASE`, and retained in `acceptedFiles` for audit.
- A file recorded under `preservedFiles` or `acceptedFiles` remains project-owned
  even if its content later becomes identical to the current starter template.
- If a project-owned starter file is missing, restore it from version control or
  recreate the intended project-owned content before applying again. LC Rules
  never silently recreates or reacquires a missing project-owned file.
- Project-specific files created after initialization are project-owned.
- Generated branch, framework, and nested-project policies become project-owned after the user accepts their preview.

## Mutation policy

1. Resolve and display the exact target root.
2. Build the complete change plan before writing.
3. Refuse symlinked destinations and malformed marker blocks.
4. Preview by default.
5. Create missing starter files.
6. Leave differing existing files unchanged and report them as `PRESERVE`.
7. Replace only a complete LC Rules marker block.
8. Keep repeated runs idempotent.

## Instruction marker

```md
<!-- lc-rules:start -->
## LC Rules

Before working in this repository, read `rules/CRITICAL.md`, then use
`rules/RULES.md` to load only the rule branches relevant to the task.
Before any Git operation, read `rules/git/RULES.md`; before creating, switching,
merging, or deleting a branch, also read every branch policy it routes to.
<!-- lc-rules:end -->
```

Do not place project-specific instructions inside this marker.

## Tailoring

After installing the baseline, inspect real project evidence such as manifests, source layout, scripts, and test configuration. Add narrow project rules only for facts that are stable and useful to future agents. Avoid speculative rules and do not duplicate material already routed elsewhere.

Record tailored decisions under the state file's `configuration` object. Do not add them
as top-level keys. The initializer preserves unknown legacy top-level keys to avoid data
loss, but new integrations must use this portable shape:

```json
{
  "configuration": {
    "status": "complete",
    "evidence": {
      "mode": "existing",
      "versions": {},
      "sources": [],
      "researchedAt": "YYYY-MM-DD",
      "referenceProject": "optional-portable-label-or-relative-path"
    },
    "git": {
      "strategy": "github-flow",
      "workflowFile": "rules/git/WORKFLOW.md",
      "workflowFileKo": "rules/git/WORKFLOW.ko.md",
      "policyFile": "rules/git/BRANCHING.md",
      "policyFileKo": "rules/git/BRANCHING.ko.md"
    },
    "projects": [
      {
        "path": "apps/web",
        "router": "apps/web/rules/RULES.md",
        "parentRouter": "rules/RULES.md",
        "instructionFiles": ["apps/web/AGENTS.md"]
      }
    ]
  }
}
```

Use `status: "baseline"` while decisions are incomplete. Set `status: "complete"` only
after the evidence and bilingual Git workflow/policy are accepted and the explicit
`projects` inventory is recorded (use `[]` only after discovery confirms there are no
nested projects). The check command validates the four configured Git documents, reciprocal
language links, unresolved template tokens, router links, and instruction markers. Do not
store credentials, absolute user paths, sensitive project data, or a reference project's
remote URL in the state file.

Commit `.leecat/lc-rules.json` with the generated rules so every collaborator and
agent validates the same portable ownership and configuration record.
