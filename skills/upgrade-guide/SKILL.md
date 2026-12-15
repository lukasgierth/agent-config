---
name: upgrade-guide
description: Use when asked for an upgrade, migration or switch guide/report between two versions of a software package, a Helm chart, or an operating system (always older → newer). Researches the real release notes for every version in between, then writes one Markdown and one self-contained HTML guide with breaking changes, ordered steps with verification, a risk table and a rollback plan. Not for greenfield installs or executing the upgrade.
---

# Upgrade Guide

Takes two versions and produces the document a human follows to move from the older one to
the newer one — plus the answer to "should we do this at all".

Read-only. Never run the upgrade, never mutate anything. The only files written are the two
report files in `$TMPDIR` (fall back to `/tmp`), or a directory the user names.

Follow the `AGENTS.md` §2/§4 planning and approval gate: write `PLAN.md` and get explicit
approval before editing files, installing dependencies, or committing.

Before any git command, set the git environment per `AGENTS.md` §9.

Report layout lives in `REPORT-FORMAT.md` next to this file. Read it before writing.

## 1. Pin what is being upgraded

Ask if not given; do not infer:

| Input | Why it matters |
|---|---|
| Target kind | `software` · `helm-chart` · `os` — selects the checklist in step 3 |
| Name and vendor/edition | `postgresql` vs `postgresql` from a fork upgrade differently |
| From-version | Exact (`16.3`, `2.1.0`, `Ubuntu 22.04`) — "old" is not a version |
| To-version | Exact; if the user says "latest", resolve it and confirm the number back |
| Environment | prod / staging / a single host — decides how much the risk table leans on rollback |

Optional: what is reachable locally (step 4).

## 2. Gather the facts, one release at a time

Every release between the two versions changes the guide — not just the last one.

- Enumerate the releases in the range (releases page, `CHANGELOG`, tag list
  `git ls-remote --tags`, chart repo `index.yaml`, distro release notes index).
- For each release, collect: breaking changes, removals, renamed/removed config keys or
  flags, changed defaults, deprecations that become errors later, required migrations,
  minimum intermediate versions ("must pass through 1.4 before 2.0").
- Software: also new minimum runtime versions (glibc, libc, kernel, node/python/java),
  database/data-format migrations, API/SDK compatibility, auth/session or token
  invalidation, license/telemetry changes, dropped platforms.
- Helm chart: also chart version ↔ `appVersion` mapping, values removed/renamed, values that
  became `required`, defaults that changed, `values.schema.json` diff, `crds/` handling,
  hooks and their delete policies, `Chart.yaml` `apiVersion` requirements, subchart
  names/conditions.
- OS: also the supported upgrade path (whether n-1 → n only, whether the vendor requires a
  tool), EOL and support window, package-manager changes, init/systemd, kernel, firmware,
  microcode, GRUB/bootloader, network stack, filesystem/`fstab`, crypto/SSH defaults,
  timezone data, and which config files the upgrade replaces rather than merges.

**Every fact gets a URL.** No URL → the fact is written as `unverified` and does not go into
a step or a breaking-change claim. If docs are unreachable, say so in the header instead of
filling the gap from memory.

## 3. Variant checklists

**`software`** — check installed-vs-required runtime; read the config schema of both
versions and diff the keys; check the data directory / DB migration is reversible; check
whether downgrade is possible at all (many app upgrades are one-way).

**`helm-chart`** — the read-only pre-checks are:

```bash
helm repo update
helm search repo <chart> --versions | head -20
helm show values <chart> --version <to> > values.to.yaml
helm show values <chart> --version <from> > values.from.yaml
diff -u values.from.yaml values.to.yaml
helm list -A -o yaml | grep -A15 <release>
helm get values <release> -n <ns> -o yaml
helm diff upgrade <release> <chart> --version <to> -f values.yaml -n <ns>
helm template <release> <chart> --version <to> -f values.yaml -n <ns> >/dev/null
```

Rules that get missed and belong in the guide:

- `helm upgrade` does **not** upgrade CRDs from `crds/`. Applying them is a separate,
  ordered, usually irreversible step.
- `--reuse-values` keeps the old values blob and silently drops new chart defaults; prefer
  `--reset-then-reuse-values` (Helm ≥ 3.14) or an explicit values file.
- Values that disappeared fail as unknown keys or, with `--reuse-values`, as silently
  ignored settings. List them.
- Immutable field changes (StatefulSet `volumeClaimTemplates`, Service `clusterIP`) need a
  documented delete/recreate, with the data-loss caveat.
- `helm rollback` restores the chart and values, not the data migration.

**`os`** — state the vendor's allowed path explicitly (switch distro only via a documented
migration, e.g. Debian ↔ Ubuntu is not an upgrade). Cover: full backup or snapshot as a
hard prerequisite, package-manager change, whether a reboot is required, config files
replaced by the upgrade (`.dpkg-dist`, `.rpmnew`, `.ucf-dist`) and the review/merge step,
removed packages, and that a rollback is snapshot-restore, not a command.

## 4. Look at the local target when it is reachable

Read-only, and record in the guide which facts came from it:

```bash
cat /etc/os-release; uname -r; nproc; free -h; df -h /
<bin> --version; <bin> --help | head -40
helm version; kubectl config current-context
systemctl list-units --failed; systemctl list-unit-files --state=enabled | wc -l
apt list --upgradable 2>/dev/null | head; dnf check-update 2>/dev/null | head
```

Nothing reachable → versions only, and say so.

## 5. Order the steps

Fixed skeleton, each step with a command, the expected result, a verification, and whether
it is past the point of no return:

1. Backup / snapshot.
2. Pre-flight: resources, disk, versions, reachability, known-blocker check, maintenance
   window and who is on call.
3. Intermediate-version hops, if the vendor requires them.
4. The upgrade itself.
5. Verification: version, health, logs, a smoke test the user names, data checks.
6. Cleanup, and the rollback point for each of the above.

"Point of no return" is a column, not a footnote: migration steps, CRD application, and OS
boot are where it usually lands.

## 6. Verdict and risk, before the steps

Open the guide with `go` | `go with caveats` | `no-go` and the one-line reason. Then a risk
table: severity, likelihood, blast radius, mitigation. Then the downtime estimate with its
assumptions. A risk with no mitigation is a blocker — say so instead of listing it politely.

## 7. Write the two files

`upgrade-<target>-<from>-to-<to>.md` then `upgrade-<target>-<from>-to-<to>.html`, same
section order, same wording, in `$TMPDIR` (fall back to `/tmp`), unless the user names
another directory. Sanitise the target and version for filenames (`/` and spaces → `-`).
Follow `REPORT-FORMAT.md` exactly. Name both absolute paths in your reply, with the
verdict, the number of breaking changes, and anything still `unverified`.

## Rules

- Never invent a release, a breaking change, or a version constraint. An unknown is written
  as unknown.
- One URL per claim; `unverified` is a label, not an excuse to soften a claim into prose.
- Do not run the upgrade or any command that changes state — not even "just to check".
- The Markdown is canonical; the HTML mirrors it. Never edit one without the other.
- If the version pair is undocumented (both in the range and the vendor's notes), that is
  the finding: report it and stop rather than reasoning from general knowledge.

<!-- ponytail: no generator script — releases and chart layouts differ too much to encode; upgrade when the same vendor gets guided repeatedly -->
