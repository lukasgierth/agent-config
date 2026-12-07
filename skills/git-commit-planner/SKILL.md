---
name: git-commit-planner
description: Use when asked to commit, stage, or create git commits. Reviews uncommitted changes in a git repo, plans how to split them into small focused commits, and creates each commit following conventional commits naming. Do not use for general git operations unrelated to committing.
---

# Git Commit Planner

## Goal

Review all uncommitted changes, group them into small, focused commits, and create each commit individually using conventional commits naming.

## Workflow

### 0. Git environment (always)

The host sandbox can block the system git config, and git then aborts with
`fatal: unknown error occurred while reading the configuration files`. Before
running any git command in any shell, set:

```bash
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL="$HOME/.config/git/config"
```

- `GIT_CONFIG_NOSYSTEM=1` — never read the system config (`/etc/gitconfig`).
- `GIT_CONFIG_GLOBAL` — makes `~/.config/git/config` the only user-level
  config file. Per `git help config`, this variable is "used instead of all
  user-level locations", replacing both `~/.gitconfig` and the default XDG
  lookup. Point it at the real file; never use `/dev/null` or a missing path,
  or the user identity and `core.hooksPath` are lost.
- The repo-local `.git/config` is still read — intended. Never create or
  edit `~/.gitconfig`.

### 1. Inspect Changes

Run these commands to understand what has changed:

```bash
git status --short
git diff          # unstaged changes
git diff --cached # staged changes
```

For each modified file, read the full diff to understand the intent.

### 2. Plan Commits

Group changes into the **smallest logical units** that still make sense on their own. Each commit should:

- Contain one cohesive change (one feature, one fix, one refactor, etc.)
- Be independently understandable without reading other commits
- Not bundle unrelated changes together

Think: "If someone bisects to this commit, does it represent one clear change?"

Prefer **many small commits** over one large commit. When in doubt, split.

### 3. Conventional Commit Naming

Every commit message must follow this format:

```
<type>[optional scope]: <short description>
```

Types:
- `feat:` — new feature or capability
- `fix:` — bug fix
- `chore:` — maintenance (deps, tooling, config)
- `docs:` — documentation only
- `refactor:` — restructuring without behavior change
- `style:` — formatting, whitespace, code style
- `test:` — adding or updating tests
- `ci:` — CI/CD pipeline changes
- `perf:` — performance improvements
- `revert:` — reverts a previous commit

Scope (optional) is a short noun in parentheses indicating what was affected, e.g. `feat(auth):`, `fix(networking):`.

Rules:
- Description is lowercase, no trailing period
- Keep the subject line under 72 characters
- Use imperative mood: "add support for X", not "added support for X"

In a Nixpkgs repository this section does **not** apply — see §3b.

### 3b. Nixpkgs repositories (mandatory override)

When the repository is Nixpkgs (remote matches `NixOS/nixpkgs`, or the repo root has
`pkgs/by-name/` and a `CONTRIBUTING.md` with a `## Commit conventions` heading), §3 is
replaced by the conventions below. Conventional-commit types (`feat:`, `fix:`, `chore:` —
with or without a scope) are never used there; the attribute name takes the prefix slot and
the verb carries the type. Source: `CONTRIBUTING.md#commit-conventions` and the per-area
README commit-convention sections (`pkgs/`, `nixos/`, `lib/`, `doc/`).

Header format:

```
(pkg-name): (from -> to | init at version | refactor | etc)

(Motivation for change. Link to release notes. Additional information.)
```

- Package change: `nginx: init at 2.0.1`, `qt6Packages.qtdeclarative: fix build`,
  `vim: 1.0.0 -> 2.0.0`, `firefox: 54.0.1 -> 55.0` (`→` is also accepted instead of `->`),
  `foo: drop`, `foo: refactor`.
- Version bumps: subject is exactly `<attr>: <old> -> <new>`, and the body must link the
  release notes or changelog.
- Package sets: use the unversioned alias (`python3Packages.requests`, not
  `python313Packages.requests`) unless the change is specific to one version. Several
  attributes in one commit: `python3Packages.{numpy,scipy}: fix build`.
- NixOS modules: `nixos/<module>: add bazBaz option` / `nixos/nginx: refactor config generation`.
- Library: `lib.<section>: check arguments`.
- Manual: `doc/<component>: add information about nix-update-script` (use this only for a
  docs-only commit; anything mixed follows the format of the code it changes).
- `maintainer-list.nix`: a separate `maintainers: add <handle>` commit, placed **before** the
  commits changing the package or module.
- Cross-cutting mechanical change: `treewide: <what>`.
- Still applies from §3: lowercase description, no trailing period, imperative mood,
  ≤72-character subject.
- One logical unit per commit; squash commits of the form `pkg-name: forgot to …` into the
  commit they belong to with `git rebase -i`.
- The AI co-author trailer (§6) still goes in the body, below a blank line after the subject.

### 4. Present the Plan

Before creating any commits, present the full plan to the user:

- List each proposed commit with its message and which files/hunks it covers
- Use the Question tool to ask for confirmation with **Yes** and **No** choices (do not use free-text prompts)
- If the user selects **No**, stop and do not create any commits

### 5. Create Commits

For each commit in the plan (in order):

1. Stage only the files/hunks for that commit (`git add <files>` or `git add -p` for partial staging)
2. Run `git commit -m "<message>"`
3. Verify the commit was created successfully

Do **not** create all commits at once. Stage and commit one at a time.

## Important Rules

- **Never commit without explicit user confirmation** — always use the Question tool with Yes/No choices, never free-text prompts
- Do not amend existing commits
- Do not force-push
- Do not commit secrets or credentials
- If pre-commit hooks reject a commit, fix the issue and retry — do not skip hooks

### 6. AI Co-Author Trailer

When any part of the changes being committed was written, generated, or
significantly edited by an AI assistant, add a `Co-authored-by:` trailer
in the commit message **body** (after a blank line following the
subject). It is not part of the conventional commit header.

Format:

```
<type>[scope]: <short description>

<optional body>

Co-authored-By: $tool AI Agent <$tool@users.noreply.local>
```

Examples:

```
feat(inventory): add cmdb distance sorting

Co-authored-by: Pi AI Agent <pi@users.noreply.local>
```

```
fix: handle missing os_version in post-run table

Co-authored-by: OpenCode AI Agent <opencode@users.noreply.local>
```

Always use the form `Co-authored-by: $tool AI Agent <$tool@users.noreply.local>` — fill in the
actual tool name (e.g. `OpenCode`, `Pi`, or `Goose`). Do not use `Assisted-by:` and do not omit
either segment.

If a human authored every line, omit the trailer.
