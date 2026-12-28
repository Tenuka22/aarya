# Contributing

- `main` is protected. Open a pull request; direct pushes are blocked, including for admins and force pushes.
- CI (`check`) must pass and the branch must be up to date before merging. Squash merge only; history is linear.
- Run `blood check` and `blood test` before pushing.
- New lessons go in `pkg/aarya.content` and must be added to `registry.blood`.
  The registry test fails if a prerequisite names a missing lesson.
- Keep `pkg/aarya.core` free of I/O.
- Lesson content about Buddhism should cite its source (sutta, commentary or reputable text).
