# LC Rules

English | [한국어](./README.ko.md)

LC Rules creates evidence-based workspace rules that Codex, Claude, and Gemini
can follow consistently.

## Quick start

Open your project with an AI agent that has LC Rules available and ask:

```text
Initialize the lc-rules skill for this project.
```

The agent handles the setup as one guided flow:

1. Discover the workspace, nested projects, existing conventions, tests, CI, and
   Git history.
2. Preview the proposed `rules/` tree without overwriting project-owned rules.
3. Inspect `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md`; add or update only the
   managed LC Rules block in existing files and create missing files.
4. Help the team choose a branch strategy and generate the bilingual Git
   workflow and branching policy.
5. Apply the approved changes and verify the completed installation.

Existing instructions outside the LC Rules marker block remain unchanged.

## What gets created

```text
rules/
├── CRITICAL.md
├── RULES.md
├── code/
├── env/
├── git/
│   ├── RULES.md
│   ├── WORKFLOW.md       # after strategy acceptance
│   ├── WORKFLOW.ko.md    # after strategy acceptance
│   ├── BRANCHING.md      # after strategy acceptance
│   └── BRANCHING.ko.md   # after strategy acceptance
├── qa/
└── team/

AGENTS.md
CLAUDE.md
GEMINI.md
.leecat/lc-rules.json
```

The exact rule branches are tailored from repository evidence and accepted team
decisions. For a new project, the agent can research current official framework
guidance. It can also reuse portable conventions from a reference project. Commit
the portable `.leecat/lc-rules.json` state file with the generated rules.

## After initialization

### Change the branch strategy

Ask:

```text
Help me change this repository's branch strategy.
```

The agent reads the current local policy, inspects hosted protections read-only,
and offers four routes:

1. Recommend by team profile
2. Choose a common strategy
3. Reuse a reference project
4. Keep and customize the current policy

After asking only for information required by the selected route, it shows the
recommendation, migration impact, and rule diff. Nothing changes until you
choose and approve the proposal.

### Create a task branch

Ask:

```text
Create a branch for A.
```

The agent:

1. Reads `rules/git/RULES.md` and the routed branching policy.
2. Checks the working tree and resolves the allowed base branch.
3. Classifies A as `feat`, `fix`, `docs`, or another policy-approved type.
4. Derives the issue ID and short slug when available, then builds the
   policy-compliant name.
5. Previews the base and branch name before creating and switching to it.

For example, a policy using `<type>/<issue-id>-<short-slug>` may turn
“APP-123 login recovery” into `feat/APP-123-login-recovery`. If required
information is missing, the agent asks only for that information. It preserves
unrelated changes and stops when switching would be unsafe.

Creating a branch does not automatically commit, push, open a pull request,
merge, or delete the branch. Request those actions separately when needed.

Other useful requests include:

```text
Use /workspace/reference-project as a reference while initializing lc-rules.
Create a branch for APP-123 login recovery and follow the repository's Git rules.
```

LC Rules previews changes before applying them, preserves unrelated work, and
does not change hosted branch protections or repository settings without
separate authorization.

## License

[MIT](LICENSE)
