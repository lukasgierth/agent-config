# agent-config

Personal configuration for AI coding agents — opencode, pi, and goose. Contains the global
`AGENTS.md` rule set and the custom skills written for it.

## Layout

| Path | What it is |
|------|-----------|
| `AGENTS.md` | Global agent rules: planning workflow, CIR-LOG clarification loop, human gate, house style, MCP/Nix conventions, conflict resolution, git environment. Source for the global `AGENTS.md` deployed to `~/.config/opencode/AGENTS.md` and `~/.pi/agent/AGENTS.md` (home-manager) and copied to `~/.config/goose/AGENTS.md`. |
| `skills/` | Custom skills, one directory per skill in the shared Agent Skills `<name>/SKILL.md` format, discovered by opencode, pi, and goose from `~/.agents/skills/`. |
| `pi-extensions/ask-user.ts` | pi extension registering the `ask_user` tool (selectable `options` or free-text input, fallback without UI). See `pi-extensions/README.md`. |
| `scripts/check-skills.py` | Pre-commit check: skill frontmatter, sibling doc references, and the README skills table match `skills/`. See `scripts/README.md`. |
| `.pre-commit-config.yaml` | Conventional-commit message check plus end-of-file/trailing-whitespace fixers. Hooks are not installed automatically — see below. |
| `.gitignore` | Ignores the local `PLAN.md` and `CIR-LOG.md` planning artifacts. |

## Skills

| Skill | Purpose |
|-------|---------|
| `add-tests` | Write tests for a function/module following the repo's existing test style and framework. |
| `dep-audit` | Detect package manager, check for outdated/vulnerable dependencies, update, verify, and propose update commits. |
| `git-commit-planner` | Split uncommitted changes into small focused conventional commits; always asks before committing. |
| `k8s-resource-audit` | Audit CPU/memory requests and limits against the last 7 days of usage; HTML report with concrete old → new suggestions. |
| `nixpkgs-package` | Add a package to Nixpkgs, update one you maintain, or register as a maintainer — conventions, hashes, vet, review, AI disclosure. |
| `release-notes` | Draft human-readable release notes from a git tag range, grouped by conventional commit type; optionally appends them to `CHANGELOG.md`. |
| `update-nix-packages` | Bump custom derivations under a flake's `packages/` to latest upstream via `nix-update`. |
| `update-docs` | Keep Markdown docs in sync with the repo: root `AGENTS.md`/`README.md`, subfolder docs, and new READMEs for undocumented code. |
| `upgrade-guide` | Research every release between two versions of a software, Helm chart or OS and write one Markdown + one self-contained HTML upgrade guide: breaking changes, ordered steps with verification, risks, rollback. |

## Install

The global `AGENTS.md` is read by all three agents:

- opencode: `~/.config/opencode/AGENTS.md` — home-manager symlink
- pi: `~/.pi/agent/AGENTS.md` — home-manager symlink
- goose: `~/.config/goose/AGENTS.md` — copied by home-manager activation
  (not a symlink)

Do not edit the deployed copies in place — symlinks and activation copies are
overwritten on the next home-manager switch; change the files here.

Skills are deployed the same way: home-manager links each
`~/.agents/skills/<name>/SKILL.md` to the Nix store copy of `skills/<name>/SKILL.md`,
and that one directory is shared by all three agents. Other skills in
`~/.agents/skills/` come from the home-manager flake, not from this repo. As with
`AGENTS.md`, do not edit the deployed files — they are overwritten on the next
home-manager switch.

## Pre-commit hooks

`.pre-commit-config.yaml` is checked in but no hook is installed by default. To enable
it locally:

```bash
pre-commit install                                  # whitespace, EOF fixers
pre-commit install --hook-type commit-msg           # conventional commit messages
```

## Editing rules

Follow the rules in `AGENTS.md` when changing this repo: every edit gets
a `PLAN.md`, ambiguity goes to `CIR-LOG.md`, and no implementation without
explicit approval.
