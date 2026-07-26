# Environment and Configuration Rules

- Never commit secrets, tokens, credentials, private keys, or production values.
- Use documented example files with placeholder values for required variables.
- Preserve existing configuration precedence unless the task explicitly changes it.
- Validate required configuration near process startup and return actionable errors.
- Do not print secret values in logs, diffs, screenshots, or command output.
- Treat deployment, permission, and production configuration changes as externally visible actions requiring exact targets.
