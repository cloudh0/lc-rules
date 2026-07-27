# Git Rules

- After a Git strategy is configured, read `WORKFLOW.md` (한국어:
  `WORKFLOW.ko.md`) before creating a task branch, preparing a commit, pushing,
  opening a pull request, or merging for the first time in this repository.
- If `BRANCHING.md` exists, load it before creating, switching, merging, or
  deleting branches. The Korean companion is `BRANCHING.ko.md`.
- If no branch policy exists, do not invent one during unrelated work; ask the team to select or generate it.
- Inspect status and the relevant diff before staging or committing.
- Stage only files that belong to the requested change.
- Exclude secrets, temporary files, backups, editor metadata, and unrelated generated artifacts.
- Do not discard working-tree changes with destructive Git commands without explicit authorization.
- Keep commit messages focused on the actual change and follow the repository's language and format.
- Allow an explicit manual branch name or base branch to override automatic naming when safe.
- Verify the remote, branch, visibility, and included files before pushing or publishing.
- Do not rewrite shared history unless the user explicitly requests it and understands the impact.
