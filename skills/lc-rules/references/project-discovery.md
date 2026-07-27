# Project discovery and rule extraction

Load this reference only for multi-project discovery, greenfield setup, nested project creation, or reference-project extraction.

## Evidence order

1. Record explicit team decisions.
2. Inspect a user-supplied reference project when present.
3. Inspect the target workspace:
   - Git roots and default branches
   - package manifests and lockfiles
   - framework, compiler, formatter, and linter configuration
   - source layout, imports, naming, error handling, tests, and generated code
   - CI, containers, deployment configuration, PR templates, and ownership files
   - recent Git history for commit and branch conventions
4. For greenfield work, identify exact framework versions and research official documentation.
5. Use community practices only as advisory evidence and label them as such.

Project names such as `*-fe` and `*-be` are discovery hints, not proof of a stack. Confirm the stack from files or an explicit team decision.

## Workspace map

Build a compact map before generating rules:

| Field | Examples |
|---|---|
| Path and role | `apps/web` frontend, `apps/api` backend |
| Git ownership | shared root, nested repository |
| Stack and version | React, NestJS, TypeScript |
| Existing instruction files | AGENTS, CLAUDE, GEMINI |
| Rule source | current project, reference path, official docs |
| Shared contracts | OpenAPI, schema package, generated client |

Do not scan dependency, build, cache, coverage, or generated-output directories unless the user explicitly asks.

## Nested project rules

- Keep the workspace root `rules/RULES.md` as the shared router.
- Create a thin `rules/RULES.md` in a nested project only when it needs local routing or overrides.
- Load broader root rules first and the nearest project rules second.
- Do not duplicate a shared rule into every frontend or backend.
- Connect nested `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` to the nearest router with the LC Rules marker.
- Do not run `init_rules.py --target <nested-project>`: that command installs a full root
  starter. Author the thin router and nested marker blocks as project-owned files, preview
  them, and record them under root `configuration.projects`.
- After any project scaffolder creates a new project, initialize or attach its rule router before implementation begins.
- Add a CI check for missing routers or malformed markers when the team wants enforcement.

Use this thin-router shape, replacing the parent paths with the exact relative paths from
the nested router's directory:

```md
# Nested project rules router

1. Read `<relative-parent-rules-path>/CRITICAL.md`.
2. Follow `<relative-parent-rules-path>/RULES.md` for shared rules.
3. Load the local branches below only when relevant.

| Task area | Local rule |
|---|---|
| Project-specific code | `code/RULES.md` |
```

For `apps/web/rules/RULES.md` pointing to root `rules/`, the parent router reference is
`../../../rules/RULES.md`. Put that repository-relative destination in
`configuration.projects[].parentRouter`; `--check` computes and verifies the actual
relative links to both the parent `CRITICAL.md` and `RULES.md`.

When a nested instruction file is required, use this distinct marker. It points to the
local thin router, which then loads the parent critical and shared rules:

```md
<!-- lc-rules:start -->
## LC Rules

Before working in this project, use `rules/RULES.md` to load the shared workspace rules and the nearest project-specific branches.
Before any Git operation, use that router to load the shared Git rules and every routed branch policy.
<!-- lc-rules:end -->
```

Record nested instruction files only when they sit at the recorded project root. If the
nested project needs no local override, omit the nested instruction file and let the
workspace-root instructions remain authoritative.

## Greenfield rules

Before coding:

1. Confirm product shape, deployment model, supported runtimes, and exact stack versions.
2. Research official, version-matched documentation.
3. Propose architecture, formatting, linting, type checking, testing, and package boundaries.
4. For frontend/backend pairs, decide API schema ownership, client generation, error envelopes, authentication, CORS, compatibility, and versioning together.
5. Record sources and research date. Treat the result as a reviewed baseline, not a continuously changing feed.

## Reference-project extraction

Classify every extracted value:

- **Reusable**: naming, layout, formatter, test shape, commit format, review workflow.
- **Requires confirmation**: API contracts, auth, database strategy, release and deployment policy.
- **Never copy**: secrets, credentials, real URLs, internal identities, repository IDs, fixed ports, production data.

Show the classification and target diff before applying it.

## Team collaboration coverage

Consider each relevant domain without forcing irrelevant rules:

- ownership and CODEOWNERS
- branch, commit, PR, review, and required-check policy
- package and service boundaries
- API/schema and backward-compatibility contracts
- database migration and rollback safety
- dependency and lockfile ownership
- environment examples and secret handling
- logging, observability, incident, and rollback behavior
- tests, QA ownership, accessibility, and supported platforms
- generated code, documentation, ADR, release, and feature-flag policy
- AI-authorship metadata and automated-agent boundaries
