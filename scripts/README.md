# scripts

- `check-skills.py` — validates each `skills/<name>/SKILL.md` (frontmatter `name`
  matches directory, non-empty `description`), backticked sibling `*.md` references, and
  that the root README `## Skills` table lists exactly the `skills/` directories.
- Run: `python3 scripts/check-skills.py` — prints `skills ok` and exits 0, or lists
  errors and exits 1. Stdlib only.
- Wired as the local `check-skills` hook in `.pre-commit-config.yaml`.
