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

Read the repository's own commit rules first — they win over §3:

- A commitlint config: `commitlint.config.js`, `commitlint.config.mjs`, `.commitlintrc*`.
- `CONTRIBUTING.md` (in Nixpkgs, §3b applies instead).
- The last 10 subjects: `git log --oneline -10`.

If a repository rule is different from this skill, use the repository rule.

Then run these commands to understand what has changed:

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

Prefer **many small commits** over one large commit. When in doubt, split. Documentation is
the exception — see §2b.

### 2b. Documentation changes are batched

Documentation means `*.md` files, README/AGENTS edits, ADRs, doc comments, and comment-only
diffs. For those, reviewability works the other way round: one sweep is one diff, and splitting
it per file only multiplies the review.

- Put every pure-documentation change into **one** `docs:` commit.
- Two at most, and only when the changes split cleanly into *fixing stale content* and *adding
  new pages*. Never split per file, per folder, or per heading.
- Documentation that belongs to a code change — the README update for the feature in the same
  work — stays in that code commit. §2 already allows it as part of one cohesive change; §2b
  only covers changes that would otherwise be docs-only commits.
- §4 is unchanged: the plan shows the single `docs:` commit and its file list before anything
  runs.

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
- `build:` — build system or dependency manifests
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

For each commit in the plan, in order. Never all at once.

#### 5.1 Check for an operation in progress (always, first)

```bash
git rev-parse -q --verify --symbolic-full-name MERGE_HEAD
git rev-parse -q --verify --symbolic-full-name CHERRY_PICK_HEAD
git rev-parse -q --verify --symbolic-full-name REVERT_HEAD
git diff --name-only --diff-filter=U --no-relative
```

Each `rev-parse` prints a ref name while that operation is in progress, and exits 1 when not.

If any of them printed, or an unmerged file is listed:

- Never unstage anything and never split the commit. The index holds the result of the
  operation; unstaging a file drops the other side of the merge or removes a conflict entry.
- Plan exactly one commit, get §4's confirmation, then run `git commit --no-edit` — no `-m`,
  no paths. Git's prepared message is the message; leave its `Conflicts:` lines in.
- If `git status --long` reports a rebase or `am` session in progress, stop and ask the user
  to finish it first.
- Unmerged files: stage a file only when you can prove it resolved — `git diff --check --
  <path>` reports no leftover conflict marker and the file is not binary. Use `git add
  --resolved -- <path>` (Git ≥ 2.56), else `git diff --check -- <path> && git add -- <path>`.
  Ask about any other unmerged file.

#### 5.2 Stage one commit's worth

```bash
git rev-parse --show-toplevel              # use `git -C <toplevel>` when not at the root
git reset -q -- <paths-of-other-changes>   # only if the index holds more than one change
git add -- <paths>
```

- Never `git add -p` or `git add -i` — both wait for stdin and hang an agent.
- Quote globs (`git add -- '*.nix'`); unquoted, the shell expands them and misses subdirectories.
- When Git quotes a path (non-ASCII), `git add` fails on it — ask instead of guessing.
- Check what you staged with `git diff --staged --name-only`, and stop on secrets (`.env`,
  `credentials.json`, private keys).

#### 5.3 Write the message

One `-m` per paragraph — Git inserts the blank line between them:

```bash
git commit -m "feat(auth): add token refresh"
git commit -m "fix(parser): accept empty input" -m "An empty file caused a crash." -m "Closes: #123"
```

Long body: write it to a temp file and use `git commit -F <file>`.

#### 5.4 Verify

```bash
git log -1 --stat --first-parent
git status --porcelain
```

The commit exists, holds the paths you staged, and reads as planned. Do not amend it — plan
the next commit instead.

## Important Rules

- **Never commit without explicit user confirmation** — always use the Question tool with Yes/No choices, never free-text prompts
- Do not amend existing commits
- Do not force-push
- Do not commit secrets or credentials
- If pre-commit hooks reject a commit, fix the issue and retry — do not skip hooks
- Never `--no-verify` — hooks live in `.git/hooks` or `core.hooksPath` (set here), and skipping them skips the commit-message check
- Never `git reset --hard`, `git rebase`, or otherwise rewrite history; the §3b squash is the only exception, and only when the user asks for it
- Never write to git config — §0 sets environment variables, not config files

### 6. AI Co-Author Trailer

When any part of the changes being committed was written, generated, or
significantly edited by an AI assistant, add a `Co-authored-by:` trailer
in the commit message **body** (after a blank line following the
subject). It is not part of the conventional commit header.

Format:

```
<type>[scope]: <short description>

<optional body>

Co-authored-By: $tool Agent <$tool@users.noreply.local>
```

Examples:

```
feat(inventory): add cmdb distance sorting

Co-authored-by: Pi Agent <pi@users.noreply.local>
```

```
fix: handle missing os_version in post-run table

Co-authored-by: OpenCode Agent <opencode@users.noreply.local>
```

```
docs: refresh the skills table

Co-authored-by: Goose Agent <goose@users.noreply.local>
```

Always use the form `Co-authored-by: $tool Agent <$tool@users.noreply.local>` — fill in the
actual tool name (e.g. `OpenCode`, `Pi`, or `Goose`). Do not use `Assisted-by:`, do not add
another qualifier such as `AI`, and do not omit either segment.

If a human authored every line, omit the trailer.
