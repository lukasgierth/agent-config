---
name: k8s-resource-audit
description: Audit CPU and memory requests/limits in a Kubernetes cluster against the last 7 days of real usage, and write a self-contained HTML report with concrete suggested values. Use when asked to right-size workloads, check over/under-provisioning, find containers with no requests or limits, or review throttling and OOM pressure. Read-only — never applies or patches manifests.
---

# Kubernetes Resource Audit

Answers one question per container: **what should its CPU/memory request and limit be,
based on the last 7 days** — and what to change now.

Read-only. Never `kubectl apply`, never patch, never edit a manifest. The deliverable is
a report a human acts on.

Report format and CSS live in `HTML-REPORT.md` next to this file. Read it before writing
the report.

## 1. Pin the cluster

```bash
kubectl config current-context
```

More than one context and the user did not name one → ask which. Record the context name,
it goes in the report header.

## 2. Find the metrics backend (7 days of history)

`kubectl top` is a point-in-time snapshot and cannot answer this. Find a
Prometheus-compatible store:

```bash
kubectl get svc -A | grep -Ei 'vmsingle|vmselect|prometheus|thanos-query|mimir|victoriametrics'
```

Forward it to a local port (adjust namespace/service/port to what you found):

| Backend | svc port | query path |
|---|---|---|
| VictoriaMetrics `vmsingle` | 8428 | `/api/v1/query` |
| Prometheus `prometheus-server` / `-operated` | 9090 | `/api/v1/query` |
| Thanos query | 10902 | `/api/v1/query` |
| Mimir | 8080 | `/prometheus/api/v1/query` |

```bash
kubectl -n <ns> port-forward svc/<name> 18428:8428 &
```

Kill the forward when the audit is done.

**No such service?** Fall back to `kubectl top pods -A --containers` and say plainly in the
report header that this is a current snapshot with no history, so throttling, OOM peaks and
trend-based suggestions are unavailable. Do not silently pretend.

## 3. Check how much history actually exists

```bash
curl -sG --max-time 60 "http://localhost:18428/api/v1/query" \
  --data-urlencode 'query=count_over_time((sum(container_cpu_usage_seconds_total{container!=""}))[7d:10m])'
```

Expected value is 1008 steps. Divide by 1008 to get coverage. Below 0.9 → retention is
shorter than 7 days; state the real window in the report header instead of claiming 7 days.

## 4. Collect the data

Grab requests/limits from kube-state-metrics. If those metrics are absent, the report can
still show usage but must not invent requests and limits.

```bash
PF=localhost:18428
WORK=$(mktemp -d)   # every intermediate file below goes here, never the repo
q() { curl -sG --max-time 180 "http://$PF/api/v1/query" --data-urlencode "query=$2" -o "$WORK/q_$1.json"; }

q cpu_p50  'quantile_over_time(0.50, sum by (namespace, pod, container) (rate(container_cpu_usage_seconds_total{container!="",container!="POD"}[5m]))[7d:10m])'
q cpu_p95  'quantile_over_time(0.95, sum by (namespace, pod, container) (rate(container_cpu_usage_seconds_total{container!="",container!="POD"}[5m]))[7d:10m])'
q mem_p95  'quantile_over_time(0.95, sum by (namespace, pod, container) (container_memory_working_set_bytes{container!=""})[7d:10m])'
q mem_max  'max_over_time(sum by (namespace, pod, container) (container_memory_working_set_bytes{container!=""})[7d:10m])'
q throttle 'avg_over_time((sum by (namespace, pod, container) (rate(container_cpu_cfs_throttled_periods_total[5m])) / sum by (namespace, pod, container) (rate(container_cpu_cfs_periods_total[5m])))[7d:10m])'
q oom      'max_over_time(kube_pod_container_status_last_terminated_reason{reason="OOMKilled"}[7d])'
q req_cpu  'kube_pod_container_resource_requests{resource="cpu"}'
q lim_cpu  'kube_pod_container_resource_limits{resource="cpu"}'
q req_mem  'kube_pod_container_resource_requests{resource="memory"}'
q lim_mem  'kube_pod_container_resource_limits{resource="memory"}'
q owner    'max by (namespace, pod, owner_kind, owner_name) (kube_pod_owner{owner_kind=~"ReplicaSet|StatefulSet|DaemonSet"})'
```

Validate before using any number — an auth error or timeout still writes a file:

```bash
for f in "$WORK"/q_*.json; do
  jq -e '.status == "success"' "$f" >/dev/null || { echo "query failed: $f"; exit 1; }
done
for name in cpu_p50 cpu_p95 mem_p95 mem_max; do
  jq -e '.data.result | length > 0' "$WORK/q_$name.json" >/dev/null \
    || { echo "empty result: $name — wrong cluster or no cAdvisor metrics"; exit 1; }
done
```

An empty `oom`, `throttle`, or `req_*` result can be legitimate — those rows stay `unknown`,
never zero.

Notes that matter:

- `throttle` is a mean over 7 days; a sustained 5 % is a real problem even if the peak was
  far higher. Report it, do not average it away in prose.
- `oom` is 1 if the container was ever OOM-killed inside the window.
- Units: CPU in cores (float), memory in bytes.
- A 7-day subquery on a small single-node store can take a minute. Do not lower `--max-time`
  to make it feel faster; raise it.
- Check the store holds the cluster you are auditing: the series carry a `cluster` /
  `prometheus` label, and the pod names must match `kubectl get pods -A`. A forward to a
  store scraping a different cluster produces a confident, entirely wrong report.

## 5. Join into one row per container

Historical series include pods that have since died. Get the live set first:

```bash
kubectl get pods -A -o json | jq '[.items[] | .metadata.namespace+"/"+.metadata.name]' > "$WORK/live.json"
```

```bash
jq -n \
  --slurpfile c50 "$WORK/q_cpu_p50.json" --slurpfile c95 "$WORK/q_cpu_p95.json" \
  --slurpfile m95 "$WORK/q_mem_p95.json" --slurpfile mmx "$WORK/q_mem_max.json" \
  --slurpfile th "$WORK/q_throttle.json" --slurpfile oom "$WORK/q_oom.json" \
  --slurpfile rc "$WORK/q_req_cpu.json" --slurpfile lc "$WORK/q_lim_cpu.json" \
  --slurpfile rm "$WORK/q_req_mem.json" --slurpfile lm "$WORK/q_lim_mem.json" \
  --slurpfile ow "$WORK/q_owner.json" --slurpfile live "$WORK/live.json" \
'
def flat($f): reduce (($f[0].data.result) // [])[] as $r ({};
  .[($r.metric.namespace)+"|"+($r.metric.pod)+"|"+($r.metric.container // "-")] = ($r.value[1]|tonumber));
def owners($f): reduce (($f[0].data.result) // [])[] as $r ({};
  .[($r.metric.namespace)+"|"+($r.metric.pod)] =
    {kind: $r.metric.owner_kind,
     name: (if $r.metric.owner_kind == "ReplicaSet"
            then ($r.metric.owner_name | sub("-[a-z0-9]+$"; ""))
            else $r.metric.owner_name end)});
(flat($c50)) as $a | (flat($c95)) as $b | (flat($m95)) as $c | (flat($mmx)) as $d
| (flat($th)) as $e | (flat($oom)) as $f | (flat($rc)) as $g | (flat($lc)) as $h
| (flat($rm)) as $i | (flat($lm)) as $j | (owners($ow)) as $o
| (($a|keys)+($b|keys)+($c|keys)+($d|keys)+($g|keys)+($i|keys)|unique)[]
| split("|") as $k
| {ns: $k[0], pod: $k[1], container: $k[2],
   cpu_p50: $a[.] , cpu_p95: $b[.], mem_p95: $c[.], mem_max: $d[.],
   throttle: $e[.], oom: $f[.],
   req_cpu: $g[.], lim_cpu: $h[.], req_mem: $i[.], lim_mem: $j[.]}
| . as $r | . + {live: (($live[0] | index($r.ns+"/"+$r.pod)) != null),
    owner_kind: $o[$r.ns+"|"+$r.pod].kind, owner_name: $o[$r.ns+"|"+$r.pod].name}
' -c > "$WORK/rows.jsonl"
```

**Self-check** before writing any verdict:

```bash
jq -c 'select(.live)' "$WORK/rows.jsonl" | wc -l                              # audited containers
kubectl get pods -A -o json | jq '[.items[].spec.containers[]] | length'      # live containers
```

The first must be ≥ 90 % of the second. The usual gap is short-lived Job/CronJob pods that
never produced a sample; name them in the report's method block. Rows with `live: false` are
pods that existed during the window and are gone — they never get a suggestion. A near-zero
first count means the join is broken (wrong label names, no kube-state-metrics) or the store
is the wrong cluster; stop and report that instead of writing a table.

Every row carries `owner_kind` and `owner_name` from `q_owner.json` for workload grouping.
Stripping the trailing hash turns a ReplicaSet name into its Deployment name — a heuristic;
if it looks wrong for a workload, use `kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.ownerReferences[0]}'`.

## 6. Classify, one verdict per row

First matching rule wins. `x > 0` means the metric is present. Any row missing `cpu_p95`,
`mem_p95`, or `mem_max` is `unknown` and gets no suggestion — checked first below.

| # | Condition | Verdict | Suggest |
|---|---|---|---|
| 1 | `mem_max >= 0.9 * lim_mem` (limit set) | `memory-risk` | raise limit to `mem_max × 1.3` |
| 2 | `oom == 1` | `memory-risk` | raise limit to `mem_max × 1.3` |
| 3 | `throttle > 0.05` and `lim_cpu > 0` | `throttled` | raise or drop CPU limit (see below) |
| 4 | no `req_cpu`, no `req_mem` | `unset` | set both from usage |
| 5 | `cpu_p95 > 0.8 * req_cpu` | `under-request` | raise CPU request to `cpu_p95 × 1.3` |
| 6 | `mem_p95 > 0.8 * req_mem` | `under-request` | raise memory request to `mem_p95 × 1.15` |
| 7 | `cpu_p95 <= 0.25 * req_cpu` and (`req_mem` absent or `mem_p95 <= 0.6 * req_mem`) | `over-provisioned` | lower to the values below |
| 8 | otherwise | `ok` | — |

As jq (verified against a live cluster; `select(.live)` drops dead pods):

```jq
select(.live) | . as $r
| ($r.lim_mem // 0) as $lm | ($r.lim_cpu // 0) as $lc
| ($r.req_cpu // 0) as $rc | ($r.req_mem // 0) as $rm
| ($r.throttle // 0) as $th | ($r.oom // 0) as $oom
| ($r.mem_max // 0) as $mm | ($r.mem_p95 // 0) as $m95 | ($r.cpu_p95 // 0) as $c95
| if $r.cpu_p95 == null or $r.mem_p95 == null or $r.mem_max == null then "unknown"
  elif ($lm > 0 and $mm >= 0.9 * $lm) or $oom == 1 then "memory-risk"
  elif ($th > 0.05 and $lc > 0) then "throttled"
  elif $r.req_cpu == null and $r.req_mem == null then "unset"
  elif ($rc > 0 and $c95 > 0.8 * $rc) then "under-request"
  elif ($rm > 0 and $m95 > 0.8 * $rm) then "under-request"
  elif ($rc > 0 and $c95 <= 0.25 * $rc and ($rm == 0 or $m95 <= 0.6 * $rm)) then "over-provisioned"
  else "ok" end
```

The `// 0` defaults are load-bearing: a null limit multiplied by 0.9 is an error in jq, and
an absent request must not be read as a passed threshold.

Suggested values (balanced policy — the report always shows the observed p95/max next to
them so a human can tighten):

- `cpu_request = ceil(cpu_p95 × 1.3)`, rounded up to 10m below 500m, 50m above; never below 10m.
- `mem_request = ceil(mem_p95 × 1.15)`, rounded up to 64Mi.
- `mem_limit = ceil(mem_max × 1.3)`, rounded up to 64Mi; never below `mem_request`.
- `cpu_limit`: keep unless rule 3 fired. CPU is compressible, so a limit that is not
  throttling buys nothing but a refusal-to-scale surprise. When rule 3 fired and the
  namespace has no `ResourceQuota` with `limits.cpu`
  (`kubectl get resourcequota -A -o json | jq '.items[] | select(.spec.hard["limits.cpu"])'`),
  suggest dropping it; otherwise suggest `max(cpu_request × 2, cpu_p95 × 2)`.
- QoS `Guaranteed` pods have request == limit: changing one side reclassifies the pod to
  `Burstable`. Flag it, do not silently break it.

## 7. Namespaces

Audit every namespace, then split the report:

- **Actions** — the namespaces a human owns.
- **Flagged, no suggestion** — `kube-system`, `kube-public`, `kube-node-lease`, the
  cert-manager / CNI / ingress / metrics stack, and anything else that provisions itself.
  Show their numbers, mark them `system`, and leave the suggestion cell empty. Their limits
  are usually deliberate and their churn is high; a suggestion there is noise that gets the
  whole report ignored.

## 8. Write the report

Follow `HTML-REPORT.md`: one self-contained HTML file, in `$TMPDIR` (fall back to `/tmp`)
or a directory the user names, opened for the user.
Numbers in tables, not prose. Every suggestion states old → new so it can be applied
without re-reading the audit.

Then state in your reply: cluster, real covered window, container count audited, and the
per-verdict counts.

## Rules

- Requests and limits are read, never written. If the user asks for the changes to be
  applied, that is a separate task with its own plan and approval.
- Never report a suggestion that is not backed by a number in the row.
- A missing metric is `unknown`, never zero. `unknown` never produces a suggestion.
- Timeouts, empty results and auth errors are reported as such — no partial table passed off
  as complete.
