# QA Rules

- Read project-specific QA guidance in `PROJECT.md` when present.
- Choose the smallest test level that can verify the changed behavior.
- Keep test setup deterministic and isolate external state.
- Name tests by behavior and expected outcome.
- Cover failure paths and boundaries when they are part of the risk.
- Do not claim a check passed unless it was actually run and completed successfully.
- Record skipped or unavailable checks with the reason and remaining risk.
