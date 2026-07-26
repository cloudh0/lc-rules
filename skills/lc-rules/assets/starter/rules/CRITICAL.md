# Critical Rules

Apply these rules before every narrower rule file.

- Preserve unrelated user changes and existing project conventions.
- Resolve the exact target before deleting, overwriting, publishing, or changing external state.
- Do not run destructive Git or filesystem commands without explicit user authorization.
- Never expose secrets, tokens, credentials, private keys, or full authorization headers.
- Keep changes inside the requested scope. Ask before expanding into a materially different action.
- Prefer reversible changes and preview risky mutations when practical.
- Report blockers and validation failures instead of hiding or bypassing them.
