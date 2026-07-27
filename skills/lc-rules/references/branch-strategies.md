# Branch strategy selection and migration

Load this reference only when selecting, generating, or changing Git branch rules.

## Contents

- [Selection routes](#selection-routes)
- [Common strategy menu](#common-strategy-menu)
- [Recommendation guide](#recommendation-guide)
- [Merge method and actor policy](#merge-method-and-actor-policy)
- [Generated local documents](#generated-local-documents)
- [Automatic branch creation](#automatic-branch-creation)
- [Policy migration](#policy-migration)

## Selection routes

Always offer the user one of these routes before setting or replacing a policy:

1. **Recommend by team profile** — derive a recommendation from team size, concurrent work, release cadence, and risk.
2. **Choose a common strategy** — present the menu below.
3. **Reuse a reference project** — extract and sanitize an existing policy.
4. **Keep/customize current** — retain the strategy and change named decisions only.

Ask the smallest number of questions needed. If the user asks for a recommendation, gather:

- active contributors and expected growth
- typical number of concurrent branches or PRs
- continuous delivery versus scheduled releases
- number of supported production versions
- compliance, security, or deployment-approval needs

## Common strategy menu

Present these one-line summaries without silently selecting one:

1. **Trunk-based** — merge tiny changes to a protected main very frequently; best for mature CI and continuous delivery.
2. **GitHub Flow** — use short-lived task branches and PRs into protected main; the general default for small and medium product teams.
3. **GitHub Flow + merge queue** — GitHub Flow with serialized, revalidated merges for teams with many concurrent PRs.
4. **Release branches** — keep short feature branches but add `release/*` or maintenance branches for scheduled or parallel-version releases.
5. **Git Flow** — use long-lived `main` and `develop` plus feature, release, and hotfix branches; choose only when its release ceremony is required.
6. **Fork + PR** — isolate external contributors in forks; suited to open-source or restricted write access.
7. **Custom/manual** — define base branches, branch types, reviews, merge method, and release behavior directly.

## Recommendation guide

Use team size only as a starting point:

- Solo or 1–2 contributors: trunk-based or lightweight GitHub Flow; still isolate non-trivial agent work in a short-lived branch.
- Roughly 2–8 contributors: GitHub Flow with protected main, required checks, and at least one reviewer.
- Larger or highly concurrent teams: GitHub Flow plus CODEOWNERS and merge queue when merge contention justifies it.
- Scheduled releases or multiple supported versions: add release/maintenance branches without adopting all of Git Flow by default.
- Regulated or high-risk work: add stricter review ownership, signed commits when supported, deployment approvals, and no-bypass protections.
- External contributors: fork + PR.

Explain tradeoffs and let release topology override headcount.

## Merge method and actor policy

Select the merge method separately from the branch strategy:

- **Squash merge** — one new base-branch commit per pull request; recommend by
  default when branch commits are working notes and simple reverts matter.
- **Merge commit** — preserve the branch graph and every commit; use when the team
  deliberately curates commit history or needs visible integration points.
- **Rebase merge** — replay individual commits into a linear base history; use
  only when each commit is independently meaningful and changed commit hashes
  are acceptable.

Also record who may merge. A low-risk team may let the designated primary task
owner self-merge after required checks. Require independent review for the risk
classes the team selects. An authorized developer can request a manual exception
to the normal actor or review policy, but the agent must preview the exception
and obtain confirmation. A local exception never bypasses enforced hosted
protections or permissions.

## Generated local documents

After the user accepts a strategy, use the templates under
`assets/git-guidance/` to generate all four project-owned files:

- `rules/git/WORKFLOW.md`
- `rules/git/WORKFLOW.ko.md`
- `rules/git/BRANCHING.md`
- `rules/git/BRANCHING.ko.md`

Keep English as the source of truth and Korean as a complete translation. Replace every
`{{...}}` token in the branching templates. Preview all four files together and route
them from `rules/git/RULES.md`.

The branching policy must include:

- protected and allowed base branches
- branch lifecycle and maximum expected lifetime
- naming pattern and allowed types
- automatic versus manual branch creation
- PR and reviewer requirements
- required checks and conversation resolution
- merge method, permitted merge actors, primary-owner self-merge, confirmed
  exception handling, and post-merge deletion
- release and hotfix behavior
- force-push, history rewrite, and deletion restrictions
- worktree policy for concurrent agents

After acceptance, record the strategy and all four portable paths under
`configuration.git` in `.leecat/lc-rules.json`. Do not set `configuration.status`
to `complete` until all four files exist, contain no template tokens, link their
language pair, and the Git router references them.

Recommended default branch name:

```text
<type>/<issue-id>-<short-kebab-slug>
```

Allow `feat`, `fix`, `hotfix`, `refactor`, `test`, `docs`, `chore`, `release`, and `spike` unless the team chooses a smaller set. Permit a manual branch name, base branch, current-branch reuse, or no-branch override.

## Automatic branch creation

Before creating a branch:

1. Inspect status and preserve unrelated changes.
2. Resolve the default or selected base branch.
3. Derive the issue ID, type, and short slug from the task. When the user says
   only "Create a branch for A", classify the type from the outcome using the
   reviewed policy rather than asking routinely.
4. Preview the branch name and base.
5. Create or reuse the branch only when the action is safe.

Never automatically delete, force-push, rewrite, or switch away from unsafe working-tree state. Use one branch and optional worktree per concurrent agent task.

## Policy migration

For `"브랜치 규칙 전환해줘"`:

1. Read current `rules/git/` files and hosted protections without mutating them.
2. Offer the selection routes again.
3. Compare old and proposed base branches, naming, PR gates, merge method, release flow, and automation.
4. Identify open branches or active releases that need a transition period.
5. Preview local rule changes and wait for explicit approval.
6. Update hosted branch protections or rulesets only after separate authorization.

Do not rewrite existing branch history just to conform to the new naming policy.
