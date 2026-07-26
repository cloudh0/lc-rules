# Structure Rules

- Put behavior in the layer that owns the domain responsibility.
- Keep public interfaces small and explicit.
- Avoid circular dependencies and cross-layer shortcuts.
- Separate reusable logic only when there is a real second consumer or a clear ownership boundary.
- Prefer cohesive files over premature micro-files, but split files that mix unrelated responsibilities.
- Record important architecture or compatibility decisions in checked-in project documentation.
- Keep generated files, temporary outputs, and source files in clearly separate locations.
