# Installation contract

Use the bundled initializer as a previewable baseline generator, not as a package manager for user-owned rules.

## Ownership

- LC Rules owns only `.leecat/lc-rules.json` and the text between its instruction markers.
- A newly created starter rule file is recorded with its template hash.
- An existing rule file with different content is project-owned and must be preserved.
- Project-specific files created after initialization are project-owned.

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
<!-- lc-rules:end -->
```

Do not place project-specific instructions inside this marker.

## Tailoring

After installing the baseline, inspect real project evidence such as manifests, source layout, scripts, and test configuration. Add narrow project rules only for facts that are stable and useful to future agents. Avoid speculative rules and do not duplicate material already routed elsewhere.
