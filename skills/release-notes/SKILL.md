---
name: release-notes
description: Use when asked to write, generate, or draft release notes or a changelog entry — "release notes", "changelog entry", "what changed since <tag>". Given a git tag range or commit list, produces human-readable release notes grouped by type. Not for README/AGENTS documentation or commit splitting.
---

# Release Notes

## Goal

Produce human-readable release notes from git history between two refs.

## Workflow

Follow the `AGENTS.md` §2/§4 planning and approval gate: write `PLAN.md` and get explicit
approval before editing files, installing dependencies, or committing.

Before any git command, set the git environment per `AGENTS.md` §9.

1. Ask the user for the range if not provided (e.g. `v1.2.0..HEAD` or `v1.1.0..v1.2.0`).
   Default to `<last-tag>..HEAD` using `git describe --tags --abbrev=0`; with no tags, cover
   the whole history.
2. Run `git log <range> --oneline --no-merges` for the commit list, plus
   `git log <range> --format='%h %s%n%b' --no-merges` when bodies are needed
   (`BREAKING CHANGE:` trailers). Strip `Co-authored-by:` / `Assisted-by:` trailers — they are
   not release-note items.
3. Group commits:
   - **Breaking Changes** — type followed by `!` (`feat!:`, `fix!:`, …) or a body containing
     `BREAKING CHANGE:`; also run `git log <range> --grep='BREAKING CHANGE' --oneline --no-merges`
   - **Features** (`feat`)
   - **Bug Fixes** (`fix`)
   - **Performance** (`perf`)
   - **Other** — non-conventional subjects plus anything else worth mentioning; skip
     `chore`/`style`/`ci` unless significant
4. Write a short summary paragraph (2-3 sentences) at the top describing the overall theme of the release.
5. Output the notes in this format (omit empty sections; date is the target ref's date:
   `git log -1 --format=%cs <to>`):

   ```
   ## vX.Y.Z — YYYY-MM-DD

   <summary paragraph>

   ### Breaking Changes
   - ...

   ### Features
   - ...

   ### Bug Fixes
   - ...
   ```

6. Ask the user whether to append this to `CHANGELOG.md` or just display it. If appending,
   read the existing `CHANGELOG.md` first and match its heading level, wording and ordering.
