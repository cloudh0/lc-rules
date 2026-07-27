# Workspace Rules

Start here, after reading `CRITICAL.md`, to select the smallest relevant rule branch.

## Loading rules

1. Starting at each target file, search upward for the nearest `rules/RULES.md`.
2. Load `CRITICAL.md` from every applicable rule tree first.
3. Load broader defaults before nearer rules; nearer rules win conflicts.
4. Load only the branches relevant to the current task.
5. Follow a project-specific rule file when a branch routes to one.
6. If a needed branch does not exist, follow local conventions rather than inventing a broad rule.

Resolve routed paths relative to the directory containing this file.

## Branches

| Situation | Load |
|---|---|
| Source changes, refactors, API or UI implementation | `code/RULES.md` |
| Test planning, test execution, manual or automated QA | `qa/RULES.md` |
| Environment variables, secrets, deployment or runtime configuration | `env/RULES.md` |
| Team ownership, reviews, shared contracts, collaboration or releases | `team/RULES.md` |
| Git staging, commits, tags, releases or pushes | `git/RULES.md` |
