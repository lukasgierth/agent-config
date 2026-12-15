# Report Format

Two files, one content:

- `upgrade-<target>-<from>-to-<to>.md` — canonical: written first, diffable, can be
  committed if the guide is kept.
- `upgrade-<target>-<from>-to-<to>.html` — self-contained: inline `<style>`, no CDN, no
  fonts, no JS. Must render on a laptop with no network.

Both live in `$TMPDIR` (fall back to `/tmp`), unless the user names another directory.
Same sections, same order, same numbers, same wording.
Write the Markdown, then port it; never let them drift.

## Section order

1. **Header** — target and kind, `from → to`, date, environment, and a source count.
   A `.warn` box / `> Unverified:` line if anything is `unverified` or a source was unreachable.
2. **Verdict** — `go` | `go with caveats` | `no-go`, one paragraph, then the single biggest
   reason it could go wrong.
3. **What changes** — 3-6 bullets: what the new version actually gives you, and what it
   takes away. This is the "why bother" section.
4. **Risk table** — `Risk | Severity | Likelihood | Blast radius | Mitigation`. Severity
   high/medium/low, no prose in cells.
5. **Breaking changes** — `Change | Affects | Action required | Source` (link in the last
   column). Unverified rows carry `unverified` in place of the link.
6. **Upgrade path** — only if intermediate versions or a specific tool are required:
   `from → 1.4 → 2.0`, one line each on why the hop exists.
7. **Pre-flight checklist** — checkbox list with the command that answers each item.
8. **Steps** — the core table: `# | Step | Command | Expected | Verify | Rollback /
   point of no return`. Ordered per `SKILL.md` step 5.
9. **Post-upgrade verification** — version, health, smoke test, data check, monitoring
   window (how long before you call it done).
10. **Rollback plan** — the mechanism, how long it stays available, and what it does not
    restore (data, CRDs, tokens, migrated schemas).
11. **Unknowns** — open questions and `unverified` items, as a list. Never omit this
    section: an empty one is a claim in itself.

## Markdown skeleton

````markdown
# Upgrade: <target> <from> → <to>

<date> · <kind> · <environment> · <n> sources

> Unverified: <what, and why it could not be sourced>   <!-- only if it applies -->

## Verdict: go with caveats

<one paragraph>

Biggest risk: <one line>

## What changes

- ...

## Risks

| Risk | Severity | Likelihood | Blast radius | Mitigation |
|---|---|---|---|---|
| ... | high | likely | all tenants | ... |

## Breaking changes

| Change | Affects | Action required | Source |
|---|---|---|---|
| ... | ... | ... | https://... |

## Upgrade path

`<from>` → `<intermediate>` → `<to>` — <why>

## Pre-flight

- [ ] Backup taken — `<command>`
- [ ] ...

## Steps

| # | Step | Command | Expected | Verify | Rollback / point of no return |
|---|---|---|---|---|---|
| 1 | ... | `...` | ... | ... | none / **no return** |

## Verify after

- ...

## Rollback

<mechanism> — available until <when>. Does not restore: <list>.

## Unknowns

- ...
````

## HTML scaffold

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Upgrade — <target> <from> → <to></title>
    <style>
      :root { --go:#059669; --caveat:#b45309; --nogo:#dc2626; --line:#e7e5e4; }
      body { font: 15px/1.55 system-ui, sans-serif; margin:0; background:#fafaf9; color:#1c1917; }
      main { max-width: 1000px; margin: 0 auto; padding: 40px 24px; }
      h1 { font-size: 24px; margin: 0 0 4px; }
      h2 { font-size: 17px; margin: 34px 0 10px; }
      .meta { color:#57534e; font-size: 13px; }
      .verdict { border-left: 3px solid var(--line); padding: 10px 16px; margin: 18px 0;
                 background:#fff; border-radius: 0 6px 6px 0; }
      .verdict.go { border-color: var(--go); } .verdict.caveats { border-color: var(--caveat); }
      .verdict.nogo { border-color: var(--nogo); }
      .verdict b { display:block; text-transform: uppercase; letter-spacing:.04em; font-size:13px; }
      .verdict.go b { color: var(--go); } .verdict.caveats b { color: var(--caveat); }
      .verdict.nogo b { color: var(--nogo); }
      .warn { background:#fffbeb; border-left:3px solid #d97706; padding:10px 14px; margin:12px 0; }
      table { border-collapse: collapse; width:100%; font-size:13px; background:#fff; }
      th, td { text-align:left; padding:7px 9px; border-bottom:1px solid var(--line);
               vertical-align: top; }
      th { background:#f5f5f4; font-weight:600; }
      td.nr { white-space: nowrap; font-weight:600; color: var(--nogo); }
      code { font: 12px/1.5 ui-monospace, monospace; background:#f5f5f4; padding:1px 4px;
             border-radius:3px; }
      pre { background:#fff; border:1px solid var(--line); border-radius:6px; padding:10px 12px;
            overflow-x:auto; }
      .task { list-style:none; padding:0; } .task li { padding:3px 0; }
      .task li::before { content:"[ ] "; color:#78716c; }
      .unverified { color: var(--caveat); font-weight:600; font-size:12px; }
      footer { color:#78716c; font-size:12px; margin-top:36px; }
    </style>
  </head>
  <body>
    <main>
      <h1>Upgrade — <target> <from> → <to></h1>
      <p class="meta"><date> · <kind> · <environment> · <n> sources</p>
      <div class="verdict caveats"><b>go with caveats</b><p>...</p></div>
      <!-- sections 3-11, same order and wording as the Markdown -->
      <footer>Sources are linked per row. Unverified items are labelled, not softened.</footer>
    </main>
  </body>
</html>
```

- `<div class="verdict go|caveats|nogo">` — class and label must match the verdict word.
- Checkbox list → `<ul class="task">`, `<code>` for every command, `<pre>` for multi-line.
- Point of no return → `<td class="nr">no return</td>`; everything else plain.
- No navigation, no TOC, no charts. The steps table is the document.

## Rules

- Tables, not paragraphs. A long paragraph in a runbook is skipped at 3 a.m.
- Every command is copy-pasteable, with the placeholder names (`<release>`, `<ns>`) written
  identically everywhere — the reader substitutes them once.
- Every breaking change states the action, not just the fact. "Removed `--foo`" is not a
  guide; "removed `--foo`, replace with `--foo-bar`" is.
- Never colour-only: the verdict and risk columns carry words.
