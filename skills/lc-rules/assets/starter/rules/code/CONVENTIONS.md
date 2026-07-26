# Code Conventions

## Before editing

- Inspect the target and its callers before changing behavior.
- State assumptions when they affect the implementation.
- Prefer the smallest change that fully solves the request.
- Search for an existing helper, pattern, or owner test before adding another.

## Changes

- Preserve unrelated edits and local formatting.
- Use names that describe domain meaning rather than implementation mechanics.
- Keep functions focused and keep side effects explicit.
- Validate inputs at trust boundaries.
- Do not silently swallow errors. Add context without leaking secrets.
- Add dependencies only when the requested behavior requires them.

## Verification

- Run the closest relevant static check or test after meaningful code changes.
- Add tests in proportion to regression risk.
- Test observable behavior rather than internal implementation details.
- Report checks that could not be run and why.
