# HTML Report Format

One self-contained file: inline `<style>`, no CDN, no external assets — it must render on a
laptop with no network. Write it to
`$TMPDIR/k8s-resource-audit-<context>-<YYYY-MM-DD>.html` (fall back to `/tmp`), or a
directory the user names, then open it (`xdg-open`, `open`, `start`). Name the absolute
path in your reply.

The reader is deciding what to change in a live cluster. Numbers and old → new values carry
the report; prose explains nothing they cannot see in the table.

## Scaffold

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Resource audit — {{context}} — {{date}}</title>
    <style>
      :root { --ok:#059669; --over:#0891b2; --under:#b45309; --risk:#dc2626; --unset:#6b7280; }
      body { font: 15px/1.5 system-ui, sans-serif; margin: 0; background:#fafaf9; color:#1c1917; }
      main { max-width: 1180px; margin: 0 auto; padding: 40px 24px; }
      h1 { font-size: 24px; margin: 0 0 4px; } h2 { font-size: 17px; margin: 36px 0 10px; }
      .meta { color:#57534e; font-size: 13px; }
      table { border-collapse: collapse; width: 100%; font-size: 13px; background:#fff; }
      th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #e7e5e4; }
      th { background:#f5f5f4; font-weight: 600; }
      td.num { text-align: right; font-variant-numeric: tabular-nums; }
      code { font: 12px/1.4 ui-monospace, monospace; }
      .warn { background:#fffbeb; border-left: 3px solid #d97706; padding: 10px 14px; margin: 12px 0; }
      .counts { display: flex; gap: 10px; flex-wrap: wrap; margin: 16px 0; }
      .count { background:#fff; border:1px solid #e7e5e4; border-radius:6px; padding: 8px 14px; }
      .count b { display:block; font-size: 20px; }
      .v { font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .03em; }
      .v-ok { color: var(--ok); } .v-over-provisioned { color: var(--over); }
      .v-under-request { color: var(--under); } .v-throttled, .v-memory-risk { color: var(--risk); }
      .v-unset, .v-unknown { color: var(--unset); }
      .system { color:#78716c; }
      section { margin-bottom: 28px; }
    </style>
  </head>
  <body>
    <main>
      <h1>CPU &amp; memory audit — {{context}}</h1>
      <p class="meta">{{date}} · window {{window}} · {{containers}} containers · {{pods}} pods</p>
      <!-- sections below, in this order -->
    </main>
  </body>
</html>
```

## Order and content

1. **Coverage warning** — only if it applies: real window shorter than 7 days, degraded
   snapshot mode with no history, kube-state-metrics absent. `.warn` box, one line each.
   In the normal case this section is absent.
2. **Counts** — one `.count` per verdict (`over-provisioned`, `under-request`, `throttled`,
   `memory-risk`, `unset`, `unknown`, `ok`) with the item count. This is what the reader reads first.
3. **Top actions** — the ≤10 rows with the largest absolute change (biggest freed CPU/memory,
   or the largest raise where risk fired). Columns: workload, container, verdict, what
   changes, why (one measured number). Sorted by impact, memory-risk first.
4. **Per-workload tables** — one table per namespace, grouped by workload, containers as
   rows:

   | Container | Verdict | CPU p50 | CPU p95 | CPU req | CPU lim | Throttle | Mem p95 | Mem max | Mem req | Mem lim | OOM | Suggested |
   |---|---|---|---|---|---|---|---|---|---|---|---|---|

   - CPU in cores to 3 decimals where < 1, else 2 (`0.012`, `1.35`); memory as `Mi`/`Gi`
     integers. `—` for absent, `?` for unknown.
   - `Suggested` reads `cpu 50m→150m, mem 256Mi→512Mi / 768Mi`, or `drop CPU limit`.
   - Rows sorted by verdict severity inside the table, then by p95.
5. **Flagged namespaces** — same table shape, `class="system"`, suggestion column empty,
   with one line saying why they are not in the suggestion set.
6. **Method** — a short block: the thresholds used (p95 ≤ 25 % of request = over-provisioned,
   throttle > 5 %, mem max ≥ 90 % of limit = risk), the headroom factors (×1.3 request,
   ×1.15 mem request, ×1.3 mem limit), the window, and the backend the numbers came from.
   This is the part that makes the report auditable; keep it as a list, not paragraphs.

## Rules

- No paragraph is longer than two lines. Tables instead.
- Every row carries the number that justified its verdict. A verdict without data does not
  ship.
- Never colour-only: the verdict column has text, not just a dot.
- Do not add charts. The points are per-container deltas; a table beats a scatter here, and
  a chart of medians hides exactly the peaks that matter.
