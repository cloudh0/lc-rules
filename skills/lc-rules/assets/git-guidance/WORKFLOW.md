# Git Collaboration Workflow

English | [한국어](./WORKFLOW.ko.md)

Use this guide to onboard contributors and agents to the repository's everyday
Git flow. Project-specific decisions belong in `BRANCHING.md`; mandatory safety
rules remain in `RULES.md`.

## Contents

- [Mental model](#mental-model)
- [Before any Git operation](#before-any-git-operation)
- [End-to-end task flow](#end-to-end-task-flow)
- [Merge method quick reference](#merge-method-quick-reference)
- [Common branch types](#common-branch-types)
- [Request examples](#request-examples)

## Mental model

- Branches organize code collaboration and integration.
- Development, staging, and production are deployment environments, not
  necessarily branches.
- Prefer promoting the same verified build artifact through environments instead
  of rebuilding different commits for each environment.
- Create branches per task or issue, not as permanent personal branches.
- Use a separate worktree when concurrent work makes switching the current
  working tree unsafe.

## Before any Git operation

1. Read `RULES.md`.
2. If `BRANCHING.md` exists, read it before creating, switching, merging, or
   deleting a branch.
3. Inspect the current branch, working-tree status, relevant remotes, and the
   intended base branch.
4. Preserve unrelated changes. Do not switch branches, discard files, or rewrite
   history when doing so could mix or lose work.
5. Resolve conflicts between this generic guide and `BRANCHING.md` in favor of
   the reviewed project-specific policy.

## End-to-end task flow

### 1. Select the task

- Confirm the issue, scope, acceptance criteria, and expected base branch.
- Determine whether the work is a feature, fix, hotfix, refactor, test, docs,
  chore, release, or spike.

### 2. Create or reuse a safe branch

- Derive the name from the project policy. A common shape is
  `<type>/<issue-id>-<short-kebab-slug>`.
- When a request such as "Create a branch for A" omits the type, infer it from
  the requested outcome: new capability → `feat`, defect correction → `fix`,
  urgent production correction → `hotfix`, structure-only work → `refactor`,
  and use the remaining documented types for test, docs, maintenance, release,
  or investigation work.
- If more than one type remains plausible, preview the recommendation and ask
  only when the choice materially changes the policy or release path.
- Preview the exact branch name and base before creating it.
- Reuse an existing task branch only when it represents the same work.
- If the policy allows automatic creation, create and switch after the safety
  checks. Otherwise ask the contributor to confirm.

### 3. Implement and verify

- Keep the branch focused on one reviewable outcome.
- Follow the repository's code, QA, environment, and team rules.
- Run the required tests, lint, type checks, builds, or manual verification.
- Update documentation, migrations, generated artifacts, and contracts when the
  change requires them.

### 4. Prepare the commit

- Inspect the diff and stage only files belonging to the task.
- Exclude secrets, temporary files, caches, backups, and unrelated generated
  output.
- Use the repository's commit format and describe the actual change.
- Do not add automated-agent attribution unless the project policy requires it.

### 5. Push the branch

- Confirm the remote, branch, upstream, and commits to be published.
- Push only after explicit authorization or an established automation policy.
- Never force-push shared history unless the reviewed policy explicitly allows
  it for the current situation.

### 6. Open the pull request

- Target the base branch defined by `BRANCHING.md`.
- Summarize the change, motivation, risk, migration or rollout impact, and
  rollback plan when relevant.
- Include test and verification results.
- Link the issue and request the required owners or reviewers.
- Keep the pull request in draft while required work or checks remain.

### 7. Review and merge

- Resolve review conversations and required checks.
- Rebase, update, or use a merge queue only as the project policy directs.
- Use the configured merge method and do not bypass protected checks.
- A designated primary task owner may self-merge without another reviewer only
  when `BRANCHING.md` explicitly allows it and all enforced hosted requirements
  pass.
- A developer may explicitly request a manual merge outside the normal actor or
  review policy. Show the unmet policy gates and exact exception, confirm it
  before acting, and proceed only within that developer's authority and the
  hosting platform's enforced protections.
- Treat approval to open a pull request as separate from approval to merge unless
  the same request includes both or the reviewed policy grants automatic merge
  authority after its gates pass.

### 8. After merge

- Delete the merged task branch when the policy allows it.
- Update local refs and worktrees without discarding unrelated changes.
- Let the delivery pipeline promote the reviewed commit or artifact through
  development, staging, and production according to the release policy.
- Record follow-up work instead of extending a completed branch indefinitely.

## Merge method quick reference

| Method | Result | Best fit | Main trade-off |
|---|---|---|---|
| Squash merge | Combines the pull request into one new commit on the base branch | Most small and medium teams that want one reversible commit per change | Individual branch commits are not preserved on the base branch |
| Merge commit | Preserves branch commits and adds a merge commit | Teams that intentionally maintain the full branch topology and curated commits | The main history becomes more complex |
| Rebase merge | Replays each branch commit onto the latest base without a merge commit | Teams that want a linear history while preserving individual commits | Commit hashes change and every commit must remain meaningful |

Select one default in `BRANCHING.md`. Use a different method only when the policy
allows it or an authorized developer confirms the reviewed exception.

## Common branch types

| Type | Use |
|---|---|
| `feat` | New user-facing or product capability |
| `fix` | Defect correction |
| `hotfix` | Urgent production correction |
| `refactor` | Structural change without intended behavior change |
| `test` | Test-only work |
| `docs` | Documentation-only work |
| `chore` | Tooling, configuration, or maintenance |
| `release` | Release preparation or supported-version maintenance |
| `spike` | Time-boxed investigation |

## Request examples

```text
Create a branch for APP-123 login recovery and follow the repository's Git rules.
Verify the current work and commit only its changes.
Push the current task branch.
Open a pull request with the change summary and test results.
Review the pull-request feedback and apply the requested changes.
Confirm that approvals and required checks are complete.
Merge the pull request according to policy and clean up the branch.
```

Commit, push, pull-request creation, merge, branch deletion, and hosted ruleset
changes are distinct actions. Do not infer authorization for later actions from
an earlier request unless the reviewed policy explicitly delegates that action.
