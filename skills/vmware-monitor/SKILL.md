---
name: vmware-monitor
description: >
  Use for read-only VMware/vSphere/ESXi inventory, health, alarms, events and VM/host/datastore
  investigations; cross-cluster or cross-vCenter triage such as "is anything on fire", "what needs
  attention now" and "what is happening around this VM". No tool changes a VMware resource. Local
  config, audit, HTML snapshots and an explicitly started daemon write local state; optional webhooks
  send disclosed operational data to configured URLs. For VM writes use vmware-aiops, NSX networking
  vmware-nsx, metrics/capacity vmware-aria, and AVI/AKO vmware-avi.
installer:
  kind: uv
  package: vmware-monitor
allowed-tools:
  - Bash
metadata: {"openclaw":{"requires":{"anyBins":["vmware-monitor","uvx"]},"optional":{"env":["VMWARE_MONITOR_CONFIG","VMWARE_TARGET_PASSWORD","VMWARE_<TARGET>_USERNAME","SLACK_WEBHOOK_URL","DISCORD_WEBHOOK_URL","VMWARE_AUDIT_APPROVED_BY"],"bins":["vmware-policy"]},"homepage":"https://github.com/vmware-skills/VMware-Monitor","emoji":"📊","os":["macos","linux"]}}
compatibility: >
  vmware-policy auto-installed as Python dependency (provides @vmware_tool decorator and audit logging). MCP tool calls and remote CLI commands audited to ~/.vmware/audit.db; CLI queries also to ~/.vmware-monitor/audit.log.
  Credentials: Each vCenter/ESXi target requires a per-target password env var in ~/.vmware-monitor/.env following the pattern VMWARE_<TARGET_NAME_UPPER>_PASSWORD (e.g., target "vcenter-prod" → VMWARE_VCENTER_PROD_PASSWORD). SLACK_WEBHOOK_URL and DISCORD_WEBHOOK_URL are optional — disabled by default, user-configured only, used solely by the opt-in daemon scanner. Daemon: the background scanner (vmware-monitor daemon start) is user-initiated only, never auto-started. Webhook payloads carry issue counts plus every critical issue and every alarm/event warning (host-log warnings and info rows are not sent): entity name and the sanitized, truncated alarm, vCenter event, or ESXi log text, or a connection error — which can include host names, IPs, and user names. No credentials from the skill's config are sent.
---

# VMware Monitor (Read-Only)

> Self-test: [guide](https://github.com/vmware-skills/marketplace/blob/main/MODEL_FIT_SELF_TEST.md).

> **Disclaimer**: This is a community-maintained open-source project and is **not affiliated with, endorsed by, or sponsored by VMware, Inc. or Broadcom Inc.** "VMware" and "vSphere" are trademarks of Broadcom. Source code is publicly auditable at [github.com/vmware-skills/VMware-Monitor](https://github.com/vmware-skills/VMware-Monitor) under the MIT license.

Read-only VMware vCenter/ESXi monitoring — 36 MCP tools, zero destructive code.

> **Read-only toward vSphere**: no code path changes vCenter/ESXi state — no power, create, delete, snapshot, or reconfigure call exists. On vCenter it opens only its login session and short-lived query handles it releases. Gate: [`tests/eval/regression/test_read_only_enforcement.py`](https://github.com/vmware-skills/VMware-Monitor/blob/main/tests/eval/regression/test_read_only_enforcement.py) (source repo, not this bundle) requires every vSphere method called to be on a reviewed allowlist, checked against pyVmomi's type metadata. It checks source, not runtime, and no CI runs it. Independent of this code: use a dedicated account with vCenter's Read-Only role.
> **Local writes** (this machine only): `init` writes `~/.vmware-monitor/config.yaml` and `.env` (0600; plaintext passwords are rewritten as `b64:` on load); audit logs `~/.vmware/audit.db` (MCP and CLI) and `~/.vmware-monitor/audit.log` (CLI); `--html` snapshots in `~/vmware-health/`; after `daemon start` only, `scan.log`, `daemon.pid` and opt-in webhook posts.
> **Companion skills**: [vmware-aiops](https://github.com/vmware-skills/VMware-AIops) (VM lifecycle), [vmware-storage](https://github.com/vmware-skills/VMware-Storage) (iSCSI/vSAN), [vmware-vks](https://github.com/vmware-skills/VMware-VKS) (Tanzu Kubernetes), [vmware-nsx](https://github.com/vmware-skills/VMware-NSX) (NSX networking), [vmware-nsx-security](https://github.com/vmware-skills/VMware-NSX-Security) (DFW/firewall), [vmware-aria](https://github.com/vmware-skills/VMware-Aria) (metrics/alerts/capacity), [vmware-avi](https://github.com/vmware-skills/VMware-AVI) (AVI/ALB/AKO), [vmware-harden](https://github.com/vmware-skills/VMware-Harden) (compliance baselines).
> | [vmware-pilot](../vmware-pilot/SKILL.md) (workflow orchestration) | [vmware-policy](../vmware-policy/SKILL.md) (audit/policy)

## What This Skill Does

| Category | Capabilities |
|----------|-------------|
| **Cluster Triage** | One-glance `get_cluster_health_summary` — cross-cluster Problems/Capacity/Health rollup with an opinionated status; customizable view |
| **Object Investigation** | "What is happening around this VM / host / datastore?" — one correlated drill-down bundle per object, plus `get_cross_vcenter_attention` — one ranked "what needs attention now?" list across every configured vCenter |
| **Inventory** | List VMs, ESXi hosts, datastores, clusters, networks |
| **Health** | Active alarms, recent events (filter by severity/time), hardware sensors, host services |
| **Performance** | Real-time host & VM CPU/memory/disk/network utilisation (PerfManager) |
| **Capacity** | Datastore thin-provisioning over-commit, resource-pool reservation/usage |
| **Infra Health** | ESXi certificate expiry, license usage/expiry, NTP configuration health |
| **Snapshots** | Inventory-wide snapshot aging & sprawl (flag old snapshots) |
| **Activity** | In-flight tasks, active login sessions |
| **VM Details** | CPU, memory, disks, NICs, snapshots, guest OS, IP |
| **Scanning** | Scheduled alarm/log scanning with Slack/Discord webhooks |
| **vSphere 9.1** | Host memory tiering (DRAM/NVMe uplift), vLCM cluster patch compliance & last-apply result, vCenter deployment size |
| **Migration Assessment** | Read-only pre-migration triage: per-VM blockers and tri-state readiness, L1 declarative dependencies, advisory waves; HTML/CSV report |
| **HyperArmor Summary** | Optional stored deployment-summary read from one configured HyperArmor Console. Fixed route only; no vCenter/ESXi call. Not validated against a real Console in this repository |

## Quick Install

```bash
uv tool install vmware-monitor==2.6.5
vmware-monitor doctor
```

## When to Use This Skill

- List or search VMs, hosts, datastores, clusters
- Check active alarms or recent events
- Get detailed info about a specific VM
- Set up scheduled monitoring with webhook alerts
- Any read-only VMware query where safety is paramount

### Alarm/Event Output: `suggested_actions` Field

`get_alarms` and `get_events` results include `suggested_actions`: ready-to-use
companion-skill calls an agent can follow. Examples: `references/capabilities.md`.

**Use companion skills for**:
- Power on/off, deploy, clone, migrate --> `vmware-aiops`
- iSCSI, vSAN, datastore management --> `vmware-storage`
- Tanzu Kubernetes clusters --> `vmware-vks`
- Load balancing, AVI/ALB, AKO, Ingress --> `vmware-avi`

## Related Skills — Skill Routing

| User Intent | Recommended Skill |
|-------------|------------------|
| Read-only vSphere monitoring | **vmware-monitor** ← this skill |
| Storage: iSCSI, vSAN, datastores | **vmware-storage** |
| VM lifecycle, deployment, guest ops | **vmware-aiops** |
| Tanzu Kubernetes (vSphere 8.x+) | **vmware-vks** |
| NSX networking: segments, gateways, NAT | **vmware-nsx** |
| NSX security: DFW rules, security groups | **vmware-nsx-security** |
| Aria Ops: metrics, alerts, capacity planning | **vmware-aria** |
| Multi-step workflows with approval | **vmware-pilot** |
| Compliance baselines (CIS / 等保 / PCI-DSS), drift detection, LLM remediation advisor | **vmware-harden** (`uv tool install vmware-harden`) |
| Load balancer, AVI, ALB, AKO, Ingress | **vmware-avi** (`uv tool install vmware-avi`) |
| Audit log query | **vmware-policy** (`vmware-audit` CLI) |

## Common Workflows

> **Diagnostic investigations**: Before running any "why is X failing / down / abnormal" workflow, follow [`references/investigation-protocol.md`](references/investigation-protocol.md). It enforces the four root-cause completeness criteria (falsifiability / sufficiency / necessity / mechanism) and the up-to-three-rounds deepening loop. Since vmware-monitor is read-only, it serves as the data source — actuation belongs to companion skills like vmware-aiops.

### Cluster Health Check ("is anything on fire?" / "what's wrong right now?")

**Judgment**: a fast triage glance, not an Aria replacement. One call rolls up hosts, VM power, CPU/memory and alarms into a ranked **top-N focus list** (`top_issues`) and per-cluster `status`. Lead with the focus list for large fleets.

1. One glance --> `vmware-monitor summary` (MCP: `get_cluster_health_summary`). Read `top_issues` first (worst first, each with a drill-down `next step`); the per-cluster table is context. `issues_total` shows how many anomalies existed before the top-N cap
2. Tighten or widen the focus --> `--top 5` for the 5 most urgent, `--top 20` for more, `--top 0` to hide the list and just see the table
3. Drill into what the list points at --> e.g. a `host_down` row → `inventory hosts`; an `alarm` row → `get_alarms`; a `capacity` row → `perf hosts` / `capacity datastores`; scope with `--cluster prod-a`
4. Reshape on request --> the output suggests edits ("add datastore free space", "only clusters needing attention"); default layout and thresholds live in [`references/health-summary-template.md`](references/health-summary-template.md) and are editable
5. Save an offline snapshot --> `vmware-monitor summary --html` writes a self-contained HTML file (no external assets, nothing uploaded) to `~/vmware-health/cluster-health-<vc>-<timestamp>.html`; `--html-path <file>` for an explicit path. It is a snapshot, not a live page — re-run to refresh
6. **On a very large fleet** --> add `--no-vms` to skip the VM rollup pass when you only need host/alarm/capacity signals
7. **`totals.clusters` is 0** --> not empty: un-clustered hosts (standalone ESXi, or a cluster-less vCenter) form the `(standalone hosts)` row, still in `totals` and `top_issues`

### Daily Health Check

**Judgment**: alarms tell you what vCenter has decided is wrong, events tell you what happened. They diverge — an event burst with no alarms often signals a metric threshold miscalibration, not "everything is fine." Read both.

1. Check alarms --> `vmware-monitor health alarms --target prod-vcenter` — focus on Red severity AND alarms older than 1 hour
2. Review recent events --> `vmware-monitor health events --hours 24 --severity warning` — look for repeated events from the same entity (a single event is noise; 50 events in an hour is a pattern)
3. List hosts --> `vmware-monitor inventory hosts` — flag hosts disconnected, in maintenance mode unexpectedly, or memory > 90%
4. **If connection fails** --> run `vmware-monitor doctor` to diagnose config/network issues
5. **If a tool says NoPermission or returns too little** --> `vmware-monitor access-info --tool <tool>` (MCP: `get_access_info`) shows what the account may do

### Object-Centered Investigation ("what is happening around this VM / host / datastore?")

**Judgment**: one call *correlates* the object with its infrastructure and recent history, so you explain the result instead of stitching five tools. Offer levels progressively; ask which level only when genuinely ambiguous.

1. **Start at the top** --> `get_cross_vcenter_attention` (CLI: `attention`). With one vCenter, skip to its `get_cluster_health_summary`.
2. **Drill into an object** --> `investigate_vm` (`investigate vm <name>`), `investigate_host`, or `investigate_datastore`: state, related infrastructure, alarms, performance and the object’s own newest-first events. Investigate related objects separately for their events.
3. **Widen or narrow** --> `--hours 72`; the bundle ends with a hint listing what is adjustable.
4. **Make it tangible** --> add `--html` for a self-contained offline snapshot in `~/vmware-health/` (no JS, nothing uploaded).
5. **If the name is unknown** --> the *teaching* error names the listing tool (`list_virtual_machines` / `list_esxi_hosts` / `list_all_datastores`).
6. **If a vCenter is unreachable** (attention only) --> listed under `unreachable` with a reason; the rest still aggregate — surface the gap.

### Performance Triage ("the cluster feels slow")
**Judgment**: inventory shows *configured* capacity (cores, GB); it cannot tell you what is actually hot. Use the real-time perf tools, then narrow.
1. Rank hosts --> `vmware-monitor perf hosts` — the busiest host floats to the top (sorted by CPU%)
2. Rank VMs on the suspect --> `vmware-monitor perf vms --limit 25` — find the noisy neighbour
3. Check for hidden storage pressure --> `vmware-monitor capacity datastores` — over-commit % > 100 means a thin datastore can fill mid-run even with "free" space showing
4. Rule out snapshot drag --> `vmware-monitor snapshots aging --only-old` — old snapshots silently degrade I/O
5. **If perf tools return empty** --> the host/VM may be disconnected or powered off (no real-time provider); confirm with `inventory hosts` / `inventory vms`

### Scheduled-Outage Pre-flight (certs, licenses, time)
1. Cert expiry --> `vmware-monitor infra certs --warn-days 60` — an expired ESXi cert drops host management
2. License headroom --> `vmware-monitor infra licenses` — catch over-allocation before it disables features
3. Time sync --> `vmware-monitor infra ntp` — `healthy: no` breaks SSO/Kerberos/log correlation (note: live offset is not exposed by the SOAP API, only config health)

### Set Up Continuous Monitoring
1. Configure webhook in `~/.vmware-monitor/config.yaml`
2. Start daemon --> `vmware-monitor daemon start`
3. Daemon scans every 15 min, sends alerts to Slack/Discord

### Pre-Migration Assessment ("what can move, and together with what?")
1. Summarise --> `vmware-monitor migration assess` (MCP: `get_migration_assessment`). Read `summary` and `coverage_gaps` first; per-VM detail is on request
2. Page the VMs --> `migration candidates --readiness blocked|unmeasured` (MCP: `list_migration_candidates`). `ready` means "readable with no blocker", not target compatibility
3. Respect the gaps --> NSX/AVI/Aria/VKS evidence, guest OS support, target profiles and L2 traffic are unmeasured; a clean dependency graph is not proof of independence
4. Keep advice separate from execution --> waves are advisory; this skill never migrates. Use `vmware-aiops` for the move and the companion skills for the gaps
5. **If scope is unknown** --> cluster/folder/vApp values are required, and an unknown value is a teaching error, not an empty result. `--destination <dir>` writes HTML + CSV. Details: [`references/migration-assessment.md`](references/migration-assessment.md)

## Usage Mode

| Scenario | Recommended | Why |
|----------|:-----------:|-----|
| Local/small models (Ollama, Qwen) | **CLI** | ~2K tokens vs ~8K for MCP |
| Cloud models (Claude, GPT-4o) | Either | MCP gives structured JSON I/O |
| Automated pipelines | **MCP** | Type-safe parameters, structured output |

## MCP Tools (36 — all read-only)

| Tool | Description |
|------|------------|
| `list_virtual_machines` | List VMs with filtering (power state, sort, limit, `folder_filter`); each VM includes `folder_path` |
| `list_esxi_hosts` | ESXi hosts with CPU, memory, version, uptime |
| `list_all_datastores` | Datastores with capacity, free space, type |
| `list_all_clusters` | Clusters with host count, DRS/HA status |
| `get_cluster_health_summary` | One-glance triage across all clusters — ranked `top_issues` focus list + per-cluster rollup with opinionated `status`. Params: `cluster_filter`, `include_vms`, `top_n`. Render per `references/health-summary-template.md` |
| `investigate_vm` | "What is happening around this VM?" — correlated drill-down with the VM’s own newest-first **event timeline** (contents listed in the workflow above). Params: `vm_name`, `hours`. Aggregated in the tool; explain, don't dump raw |
| `investigate_host` | Same correlated drill-down around an ESXi host. Params: `host_name`, `hours` |
| `investigate_datastore` | Same correlated drill-down around a datastore. Params: `datastore_name`, `hours` |
| `get_cross_vcenter_attention` | "What needs attention now?" across **every** configured vCenter — one globally-ranked `top_issues` list (each tagged with its `vcenter`) + per-target rollup; unreachable targets degrade gracefully. Params: `cluster_filter`, `top_n` |
| `list_all_networks` | Networks with attached VM count and accessibility |
| `get_alarms` | Active alarms: `suggested_actions`, acknowledger, `condition_now` (`cleared` = stale) |
| `get_events` | Events by severity and time window (`start`/`end`) |
| `get_host_sensors` | Hardware sensor status per host with green/yellow/red health; `interpretation_note` says what an aggregate red memory sensor cannot establish |
| `get_host_services` | Host service status (running state and startup policy), optionally filtered by host |
| `get_vm_info` | Detailed VM info (CPU, memory, disks, NICs, snapshots) |
| `list_vm_snapshots` | Snapshot list for one VM with nesting hierarchy (read-only) |
| `get_host_performance` | **Real-time** host CPU/mem/disk/net utilisation (PerfManager); busiest first |
| `get_vm_performance` | **Real-time** VM CPU/mem/balloon/swap/disk/net utilisation (top 25 by default); powered-on only |
| `find_aging_snapshots` | Inventory-wide snapshot sweep with age + sprawl; flags snapshots older than N days |
| `get_vm_backup_snapshot_history` | Backup windows for one VM from snapshot task history; a lower bound, not job duration |
| `get_certificate_status` | Per-host ESXi management certificate expiry (days until expiry, expiring flag) |
| `get_license_status` | Licenses and per-asset `assignments` |
| `get_ntp_status` | Per-host NTP config health (servers + ntpd state); live offset not in SOAP API |
| `get_datastore_capacity` | Datastore over-commit (provisioned vs capacity); thin-provisioning risk |
| `get_resource_pool_usage` | Resource-pool CPU/memory reservation, limit, and current usage |
| `list_active_tasks` | In-flight (and recently completed) vCenter tasks with progress/errors |
| `list_active_sessions` | Who is logged in, and from which client |
| `get_access_info` | Account in use, and whether it holds a tool's privileges on the root folder (`undetermined` is not granted) |
| `scan_host_logs` | ESXi host log trouble lines, grouped by pattern (CLI: `scan logs`) |
| `get_host_memory_tiering` | **vSphere 9.1** — per-host memory tiering (DRAM/NVMe tiers) + NVMe uplift ratio (pyVmomi `hardware.memoryTierInfo`, needs ESXi 8.0U3+). Params: `host_name`, `limit`. Returns the list envelope |
| `get_cluster_patch_compliance` | **vSphere 9.1** — vLCM software (patch) compliance for one cluster over vSphere Automation REST. Param: `cluster` (MoID, e.g. `domain-c123`). `available:false` = vCenter answered 503 (likely mid-patch), not an error; `non_compliant_hosts` is `null` when the host-status field is unknown, never a false 0 |
| `get_cluster_last_apply_result` | **vSphere 9.1** — result of the last vLCM remediation (apply) on one cluster (REST). Param: `cluster` (MoID). Reports outcome only; never runs a remediation |
| `get_vcenter_deployment_size` | **vSphere 9.1** — vCenter appliance deployment size class (REST, NEW in 9.1). `available:false` on 503 |
| `get_migration_assessment` | Read-only pre-migration summary: tri-state readiness, blocker counts, L1 dependency waves, coverage gaps, method notes. Details/files only on request; never migrates |
| `list_migration_candidates` | Paginated per-VM readiness rows (blocked → unmeasured → ready) with name/readiness filters |
| `get_hyperarmor_deployment_summary` | Optional read of a stored HyperArmor deployment summary from an explicitly configured Console alias. One fixed route (`/api/v1/deployment/summary`), bearer token from the alias's `token_env`, CA file required. Counts only; per-row names are never returned. Not validated against a real Console |

> **vSphere 9.1 honesty**: the three REST endpoints are spec-verified; their JSON fields are read defensively and each result self-labels pending live 9.1 replay. `get_host_memory_tiering` needs 8.0U3+; older targets get a teaching error. See `references/capabilities.md`.

No tool modifies, creates, or deletes any vCenter/ESXi resource.
Performance/capacity readings are point-in-time samples — this skill retains no
history, so it never reports a fabricated "trend" or runway date.

### List result shape

The 22 row-listing tools above (including `get_host_memory_tiering` and
`list_migration_candidates`) return `{items, returned, limit, total, truncated,
hint}`, not a bare array. Read `truncated` before summarising: `true` means more
rows exist; `false` makes empty `items` a checked "found none" (for
`scan_host_logs`, only if `logs_unavailable` is empty too). A `null` `total`
(`get_events`, `scan_host_logs`) is deliberate. Aggregate tools return
purpose-built objects — see `references/capabilities.md`.

## Read-Only by Design

All 36 tools are read-only: 35 are vSphere reads and one is a fixed HTTPS read of a HyperArmor deployment summary (local writes: see top). Running
with local or small models? See
[`references/agent-guardrails.md`](references/agent-guardrails.md).

## CLI Quick Reference

```bash
vmware-monitor summary [--top 10] [--cluster <substr>] [--html] [--target <t>]
vmware-monitor inventory vms|hosts|datastores|clusters|networks [--target <t>]
vmware-monitor health alarms|events|sensors|services [--target <t>]
vmware-monitor perf hosts|vms [--target <t>]
vmware-monitor capacity datastores|pools [--target <t>]
vmware-monitor infra certs|licenses|ntp [--target <t>]
vmware-monitor snapshots aging [--only-old] [--target <t>]
vmware-monitor vm info <vm-name> [--target <t>]
vmware-monitor memory tiering [--host <esxi>] [--target <t>]        # vSphere 9.1
vmware-monitor patch compliance|last-apply <cluster-moid> [--target <t>]   # vSphere 9.1 (vLCM)
vmware-monitor deployment-size [--target <t>]                      # vSphere 9.1
vmware-monitor migration assess [--scope cluster|folder|vapp --scope-value <v>] [--details] [--destination <dir>]
vmware-monitor migration candidates [--readiness blocked|unmeasured|ready] [--name <substr>] [--limit 50]
vmware-monitor hyperarmor-summary --target <console-alias> [--config <file>]   # optional Console
vmware-monitor scan now | scan logs [--host <name>] | daemon start|stop|status | doctor [--skip-auth]
```

> Full CLI reference (all flags + activity/tasks/sessions): see `references/cli-reference.md`

## Troubleshooting

### Alarms returns empty but vCenter shows alarms
The `get_alarms` tool queries triggered alarms at the root folder level. Some alarms are entity-specific — try checking events instead: `get_events --hours 1 --severity info`.

### "Connection refused" error
1. Run `vmware-monitor doctor` to diagnose
2. Verify target hostname/IP and port (443) in config.yaml
3. Verify TLS (`verify_ssl: true`); use `SSL_CERT_FILE` for private CAs. Lab-only `verify_ssl: false` disables certificate/hostname checks, risking impersonation/credential interception.

### Events returns too many results
Use severity filter: `--severity warning` (default) filters out info-level events. Use `--hours 4` to narrow time range.

### VM info shows "guest_os: unknown"
VMware Tools not installed or not running in the guest. Install/start VMware Tools for guest OS detection, IP address, and guest family info.

### Doctor passes but commands fail with timeout
vCenter may be under heavy load. Try targeting a specific ESXi host directly instead of vCenter, or increase connection timeout in config.yaml.

### Every command fails with "session is not authenticated"
The account has no vSphere role. Assign one (Read-Only or higher) on the vCenter root folder; `vmware-monitor doctor` reports this case by name.

### Should I set `environment:` on a read-only skill?
Optional: add `environment: production|staging|lab` to each target. Reads are never
gated by it; it lets an environment-scoped `deny` rule in `~/.vmware/rules.yaml`
block writes by other skills on the same vCenter. Example: `references/setup-guide.md`.

## Setup

```bash
uv tool install vmware-monitor==2.6.5
vmware-monitor init      # guided: prompts for host/user/password, writes config + .env (chmod 600), then verifies
```

`init` stores the password grep-safe (obfuscated `b64:`, never plaintext) and
locks `.env` to 0600. Prefer it over hand-editing; manual steps:
`references/setup-guide.md`.

> Full setup guide, security details, and AI platform compatibility: see `references/setup-guide.md`

## Audit & Safety

MCP calls (`@vmware_tool`) and remote CLI commands (`@audited`) are audited via vmware-policy; CLI queries also append to `~/.vmware-monitor/audit.log`:
- Every MCP call and remote CLI command logged to `~/.vmware/audit.db` (SQLite)
- Policy rules enforced via `~/.vmware/rules.yaml` (deny rules, maintenance windows, risk levels)
- Risk classification: each tool tagged as low/medium/high/critical
- View recent operations: `vmware-audit log --last 20`
- View denied operations: `vmware-audit log --status denied`

## License

MIT — [github.com/vmware-skills/VMware-Monitor](https://github.com/vmware-skills/VMware-Monitor)
