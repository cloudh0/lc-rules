# Code Rules Router

Read `CONVENTIONS.md` before changing source code. Read `STRUCTURE.md` when planning new modules, public interfaces, file moves, or cross-layer changes.

## Project rules

- If `PROJECT.md` exists beside this file, load it after the relevant shared rules.
- If a narrower rule file exists for the target framework, service, or package, load it only for targets in that scope.
- Prefer established project patterns over introducing a new framework, dependency, or abstraction.

## Selection

| Situation | Load |
|---|---|
| Implementation, refactoring, debugging or tests | `CONVENTIONS.md` |
| New modules, file layout, layer boundaries or API design | `STRUCTURE.md` |
| Project-specific commands, stack or architecture | `PROJECT.md` when present |
