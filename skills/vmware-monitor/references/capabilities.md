# Capabilities (Read-Only)

Detailed feature tables for `vmware-monitor`.

## List result envelope

The 20 list-returning MCP tools — `list_virtual_machines`, `list_esxi_hosts`,
`list_all_datastores`,
`list_all_clusters`, `list_all_networks`, `get_alarms`, `get_events`,
`get_host_sensors`, `get_host_services`, `scan_host_logs`, `list_active_tasks`,
`list_active_sessions`, `get_datastore_capacity`, `get_resource_pool_usage`,
`get_certificate_status`, `get_license_status`, `get_ntp_status`, `get_host_performance`,
`get_vm_performance`, `list_vm_snapshots` — return the family list envelope rather
than a bare array:

```json
{"items": [...], "returned": 50, "limit": 50, "total": 213,
 "truncated": true, "hint": "Showing 50 of 213. Raise limit or narrow the query..."}
```

| Key | Meaning |
|-----|---------|
| `items` | The rows, in the tool's documented order |
| `returned` | `len(items)` — check this before claiming "no data" |
| `limit` | The limit that produced this page; `null` when unlimited |
| `total` | Real collection size, or `null` when the backing API does not report one |
| `truncated` | `true` = more rows exist behind this page; `false` = this is complete |
| `hint` | What to do about truncation; `null` when complete |

Two tools report `total: null` on purpose: `get_events` (events are read newest
first and the read stops at 5000 — `read_truncated: true` and `read_note` say
when it did and how far back it got) and `scan_host_logs` (only the last N lines
per log are read). The investigation bundles add `timeline_note` when their
timeline is not every event in the window: how many of how many are shown, and
which scopes' reads stopped at 5000. Everywhere else the total is a real count taken before the
limit was applied, which is what lets a full page be recognised as complete
instead of flagged as possibly-truncated.

`scan_host_logs` reports its selected `log_keys` and adds coverage evidence: `logs_unavailable`, one row per
host/log it could **not** read, with the reason (for example, the account lacks
`Global.Diagnostics`, which `BrowseDiagnosticLog` requires). Its `items` holds
only the lines that matched a trouble pattern in the logs it *did* read, so an
empty `items` with `truncated: false` means "checked, found none" only when
`logs_unavailable` is empty as well. With unread logs, the honest answer is
"nothing matched in the logs that could be read" — name the ones that could not.

`get_host_sensors` adds `interpretation_note` when sensor rows exist. A red
aggregate memory sensor reports the named sensor's health; by itself it does
not identify a DIMM or slot, establish ECC errors, or predict host failure.
Use component-level diagnostics before making those claims. The sensor rows
remain unchanged, so a sensor that explicitly names a component is not
silently reclassified as aggregate.

By default `scan_host_logs` groups repeated lines by pattern, per log: each item has `count`,
`hosts`, `first_seen` / `last_seen` (the log's own timestamps), `severity`, `log_level`, `pattern`
and one `sample`; `lines_matched` is the ungrouped count and `group=false` returns one row per
line. Severity follows the level ESXi wrote on the line (`Cr`/`Al`/`Em` critical, `Er`/`Wa`
warning, `In`/`No`/`Db` info); a line containing "critical", "panic" or "corrupt" is critical
whatever its level.

The envelope adds ~30 tokens to a response. It exists because a bare list gave
smaller models nothing to distinguish a complete answer from page one, and they
sometimes resolved that ambiguity as "no data was returned"
(VMware-AIops issue #31).

`list_virtual_machines` adds one extra key to the envelope, `mode` (`"full"` or
`"compact"`), and reuses `hint` for the compact-mode note; its `total` is the
count after `power_state` / `folder_filter` are applied and before `limit`.

Tools with purpose-built return objects — `get_vm_info`, `find_aging_snapshots`,
`get_cluster_health_summary`, `get_cross_vcenter_attention`,
`get_hyperarmor_deployment_summary`, and the three `investigate_*` tools — are
unaffected.

## Automation Level Reference

Each operation is classified by autonomy level per the Enterprise Harness Engineering framework. **vmware-monitor is L1/L2 only by design** — no vSphere write operations exist in the codebase, gated by an allowlist test in the source repository.

| Level | Meaning | Agent autonomy | Examples in this skill |
|:-:|---|---|---|
| **L1** | Read-only, raw data | Always auto-run | `list_virtual_machines`, `list_esxi_hosts`, `get_alarms`, `get_events`, `list_all_datastores`, `list_all_clusters`, `get_host_performance` |
| **L2** | Read + analysis / recommendation | Always auto-run | `get_cluster_health_summary`, `get_cross_vcenter_attention`, `find_aging_snapshots`, the three `investigate_*` tools, scheduled scan reports, log pattern matching (error/fail/critical/panic/timeout), alarm correlation, daemon-driven webhook digests |
| **L3** | Single write — user must approve | *N/A* | — *(use [vmware-aiops](https://github.com/vmware-skills/VMware-AIops) for write operations)* |
| **L4** | Multi-step plan / apply workflow | *N/A* | — *(use [vmware-pilot](https://github.com/vmware-skills/VMware-Pilot) for orchestration)* |
| **L5** | Auto-remediation from learned pattern | *N/A* | — *(remediation is out of scope by design)* |

**Notes**:
- No tool changes vCenter/ESXi state, so agents can call them without confirmation — gated by [`tests/eval/regression/test_read_only_enforcement.py`](https://github.com/vmware-skills/VMware-Monitor/blob/main/tests/eval/regression/test_read_only_enforcement.py) (source repository; a check on the code as written, run by the test suite — there is no CI). Results still carry sensitive inventory, event, log, and session data: scope the account as in `setup-guide.md` → Least Privilege.
- Local files the skill writes (config, `.env`, audit logs, HTML snapshots, daemon state) are listed in `setup-guide.md` → What "read-only" covers.

## 0. Cluster Health Summary (triage)

CLI `summary`, MCP `get_cluster_health_summary`. One aggregated read for a fast
cross-cluster "is anything on fire?" glance — the operator's first look, not an
Aria Operations replacement.

On MCP Apps hosts this tool also names the self-contained
`ui://vmware-monitor/cluster-health.html` view. Its **Investigate** buttons call
`investigate_host` or `investigate_datastore` through ordinary MCP requests,
so role checks, Policy and audit still apply. Other hosts see the unchanged
text result. The UI resource and real vCenter calls have been exercised over
the production HTTP transport; third-party host rendering remains unverified.

| Aspect | Detail |
|--------|--------|
| Passes | 4 batched `RetrievePropertiesEx` calls (clusters, hosts, VMs, datastores) — never one per object (issue #31 class) |
| Focus list | `top_issues`: individual anomalies (disconnected hosts, triggered alarms, capacity/HA, datastores thin-provisioned past `DATASTORE_OVERCOMMIT_WARN_PCT=100` — `scope: datastore`) flattened + ranked worst-first, capped at `top_n`; `issues_total` reports pre-cap count. Alarm names and definitions resolved in one batched call (no N+1) |
| Alarm issues | Carry `condition_now` (`holds` / `cleared` / `unknown`, as `get_alarms`) and `acknowledged_days` (null when not acknowledged). Only `cleared` ranks after the other issues; `unknown` keeps its severity rank — not re-checked, possibly still live. `object` is `vCenter appliance <address>` for alarms vCenter raises about itself |
| Next step | `drilldown` names MCP tools; the CLI table and HTML snapshot name CLI commands |
| Rollup | Per cluster: hosts connected/total, VM power, live CPU/mem %, HA/DRS, alarm counts (cluster + host) |
| Status | Opinionated `ok` / `warn` / `critical` + plain-language `attention` reasons; sorted worst-first |
| Thresholds | `CPU_MEM_WARN_PCT=85`, `CPU_MEM_CRIT_PCT=95` (named constants in `ops/cluster_summary.py`); disconnected host or critical alarm forces `critical` |
| Customizable | Columns/thresholds/layout in [`health-summary-template.md`](health-summary-template.md); response carries a `customization_hint` |

The response also includes `endpoint`: `api_type`, `version`, `build` from
ServiceContent.about. These identify the connected vCenter or standalone ESXi,
not a host selected from inventory. Missing/non-string fields are null. A failed
metadata read adds a minimal `unavailable` note and preserves collected health.

### `get_cluster_health_summary` — input parameters

| Parameter | Type | Default | Behavior |
|-----------|------|---------|----------|
| `target` | str (optional) | default target | Named vCenter/ESXi target |
| `cluster_filter` | str (optional) | None (all) | Case-insensitive substring; suppresses standalone-hosts bucket |
| `include_vms` | bool | True | Roll up VM power counts; False skips the VM pass (faster on huge fleets) |
| `top_n` | int | 10 | Cap the `top_issues` focus list; `issues_total` keeps the pre-cap count; 0 hides the list |

**`totals.clusters` counts real clusters only.** Hosts that belong to no cluster
— a standalone ESXi target, or standalone hosts under a vCenter — are rolled into
a `(standalone hosts)` row, and alarms raised above any cluster or host get a
`(vCenter-level)` row when there are any; neither row is counted as a cluster. Their hosts, VMs and alarms still count in the
other `totals` fields and feed `top_issues`. So a vCenter with only standalone
hosts reports `clusters: 0` next to a non-zero `hosts_total` and a populated
standalone row: read that row, not an alternative tool. `cluster_filter` hides
the standalone row, so a filtered `clusters: 0` means the filter matched nothing.

**Typical response tokens**: ~120–400 (one compact row per cluster + totals);
scales with cluster count, not VM count. This is the aggregation-in-the-tool
pattern — the model never sees raw inventory.

### `get_cross_vcenter_attention` — overlapping targets

CLI `attention`. Targets can overlap: an ESXi host configured as its own target
may also be managed by a configured vCenter. Identity is read, never taken from
names:

| Field | Meaning |
|-------|---------|
| `totals.vcenters` / `esxi_targets` / `unidentified_targets` | Targets by endpoint type (`about.apiType`); a type that cannot be read is `unidentified`, never counted as a vCenter |
| `totals.hosts_total` / `hosts_connected` | A host reached through a vCenter and as its own ESXi target counts once (`summary.hardware.uuid`). Not applied under `cluster_filter` |
| `targets[].endpoint` / `shared_hosts` | `vCenter` / `ESXi host` / `unknown`, and how many of the target's hosts another target already counted |
| `top_issues[].also_seen_via` | On a datastore issue: the same volume (`summary.url`) seen through an ESXi target that the vCenter manages — `[{vcenter, detail}]`, that view's own figure |

Only a real overlap is merged: an ESXi target whose host a single vCenter target
reports. A hardware UUID seen on two hosts of one target, on hosts of two vCenter
targets, or a known SMBIOS placeholder (`03000200-0400-0500-0006-000700080009`,
all zeros, all f) is not an identity. Two vCenters sharing an NFS datastore keep
both issues, each with its own figure.

## 1. Inventory

| Feature | vCenter | ESXi | Details |
|---------|:-------:|:----:|---------|
| Cluster health summary | Y | N | Cross-cluster triage rollup with opinionated status — CLI `summary`, MCP `get_cluster_health_summary` |
| List VMs | Y | Y | Name, power state, CPU, memory, guest OS, IP, `folder_path` (vCenter inventory folder, e.g. `/Datacenters/Production/Web Tier`) |
| List Hosts | Y | Self only | CPU cores, memory, ESXi version, VM count, uptime |
| List Datastores | Y | Y | Capacity, free/used, type (VMFS/NFS), usage % |
| List Clusters | Y | N | Host count, DRS/HA status |
| List Networks | Y | Y | Network name, associated VM count, accessibility — CLI `inventory networks`, MCP `list_all_networks` |

### `list_virtual_machines` — input parameters

| Parameter | Type | Default | Behavior |
|-----------|------|---------|----------|
| `target` | str (optional) | default target | Named vCenter/ESXi target from `config.yaml` |
| `limit` | int (optional) | None (all) | Max VMs to return |
| `sort_by` | str | `name` | `name` \| `cpu` \| `memory_mb` \| `power_state` \| `folder_path` |
| `power_state` | str (optional) | None | `poweredOn` \| `poweredOff` \| `suspended` |
| `fields` | list[str] (optional) | auto | Subset of: `name`, `power_state`, `cpu`, `memory_mb`, `guest_os`, `ip_address`, `host`, `uuid`, `tools_status`, `folder_path` |
| `folder_filter` | str (optional) | None | Case-insensitive substring match against `folder_path` (CLI `--folder-filter`, MCP `folder_filter`). Example: `folder_filter="Production"` returns VMs anywhere under any folder whose path contains "production" (including nested subfolders like `/Datacenters/Production/Web Tier`). |

### `list_virtual_machines` — response fields

Each VM dict in the `vms` array contains:

| Field | Description |
|-------|-------------|
| `name` | VM name |
| `power_state` | `poweredOn` / `poweredOff` / `suspended` |
| `cpu` | vCPU count |
| `memory_mb` | RAM in MB |
| `guest_os` | Guest OS full name (full mode only) |
| `ip_address` | Guest IP from VMware Tools (full mode only) |
| `host` | ESXi host name (full mode only) |
| `uuid` | VM UUID (full mode only) |
| `tools_status` | VMware Tools running status (full mode only) |
| `folder_path` | vCenter inventory folder path, e.g. `/Datacenters/Production/Web Tier`. Returned in both compact and full modes. |

## 2. Health & Monitoring

| Feature | vCenter | ESXi | Details |
|---------|:-------:|:----:|---------|
| Active Alarms | Y | Y | Severity, alarm name, entity, timestamp, who acknowledged it and when, and `condition_now` (holds / cleared / unknown) |
| Event/Log Query | Y | Y | Filter by time range, severity; 50+ event types |
| Hardware Sensors | Y | Y | Per-sensor `type` (temperature/voltage/fan...), reading, unit, and health `status` (green/yellow/red); connected hosts with no sensors in `hosts_without_sensors` with their CIM Server (`sfcbd-watchdog`) state and a `sensors_note` — CLI `health sensors`, MCP `get_host_sensors` |
| Host Services | Y | Y | hostd, vpxa running/stopped status — CLI `health services`, MCP `get_host_services` |

### Stale alarms — `condition_now`

vCenter keeps an alarm triggered until something resets it. `get_alarms` re-evaluates the
**state** parts of each alarm's definition against the object's current properties:
`holds` (live), `cleared` (still shown, but the condition is false now — reset it after
confirming), or `unknown` (event- or metric-based, or a property could not be read; never
guessed). `stale_alarms` counts the cleared ones and `stale_note` explains. On a lab vCenter
8.0.3, "Host connection and power state" was red for eleven days on a connected host and now
reads `cleared` with the note `runtime.connectionState is connected, not notResponding`.

One event-raised alarm is decided anyway, because the skill reads the evidence: an
expired-vCenter-license alarm (`com.vmware.license.VcLicenseExpiredEvent`) is checked
against the license this vCenter itself is assigned (matched by `about.instanceUuid`, one
`QueryAssignedLicenses` call, only when such an alarm is present). A readable, unexpired
expiry gives `cleared`; an expired one gives `holds`; unreadable assignments, no row for
this vCenter, or evaluation mode stay `unknown`.

`object_label` names alarms about the vCenter appliance itself that sit on the inventory
root ("Datacenters") — e.g. `vCenter appliance 192.168.60.16` — recognised from the
definition's event type (`vim.event.ResourceExhaustionStatusChangedEvent`,
`com.vmware.vc.system.RootPasswordExpiredEvent`) and its `_sourcehost_` comparison. It is
null otherwise. `entity_name` is unchanged, because vmware-aiops resolves it.

## 2a. Performance, capacity and vSphere 9.1 reads — result fields

`investigate_host.object.build` is the exact collected ESXi build, or null when unreadable.
For ungrouped `scan_host_logs` rows, `time`/`log_time` describe the log event and `observed_at` describes
the scan; missing event time is null. Patch compliance and last-apply `fields` preserve nested
`base_image`/`components`; `_omitted_entries` and `_unmeasured` mark size/depth limits explicitly.

| Tool (CLI) | Field | Meaning |
|------------|-------|---------|
| `get_vm_performance` (`perf vms`) | `mem_ballooned_mb` | `mem.vmmemctl.average` — memory reclaimed by the balloon driver; above 0 means host memory pressure or a limit |
| `get_vm_performance` | `mem_swapped_mb` | `mem.swapped.average` — guest memory the host swapped to disk |
| `get_vm_performance` | `mem_usage_pct` | `mem.usage.average` — *active* guest memory over configured, not consumed; can read low on a VM under pressure (CLI column "Active mem %") |
| `get_vm_performance` | `counters` (envelope) | The vSphere counter and meaning behind every row field |
| `get_datastore_capacity` (`capacity datastores`) | `view` / `view_note` (envelope) | `vCenter` / `ESXi host` / `unknown`: whose figure this is. Each endpoint sums provisioned space over the VMs *it* has registered, so a vCenter and a directly-reached ESXi host can differ for one datastore — also with the same `vm_count`, because each endpoint aggregates uncommitted space itself |
| `get_datastore_capacity` | `vm_count` | VMs the endpoint has registered on the datastore — the ones `provisioned_gb` covers |
| `get_datastore_capacity` | `vms_not_connected` | Those VMs the endpoint reports as orphaned / inaccessible / disconnected, as `name (state)`; null when the state could not be read |
| `get_vcenter_deployment_size` (`deployment-size`) | `available: false`, `reason`, `requires` | The appliance reported a version below 9.1 — an answer, not a failure (audited `ok`). If the version cannot be read, the call still returns an error that explains the 9.1 floor without claiming a build. An ESXi target gets an error saying these REST reads need a vCenter target |

### `get_access_info` — what the configured account may do

`get_access_info(tool=None, target=None)` (CLI `access-info`) asks the target about this
server's own session (`HasPrivilegeOnEntities`, which needs only System.View) and returns
`{target, account, checked_on, privileges, ...}`: with `tool`, a `tool` object
`{name, requires, verdict, meaning, missing_at_root}`; without it, every tool sorted into
`tools_granted_at_root` / `tools_not_granted_at_root` / `tools_undetermined` /
`tools_no_privilege_needed`; plus `direct_permissions` (role, object, propagate) granted to
the account by name. Checked on the **root folder** only — `not_granted_at_root` may still
be granted on a cluster, folder or VM, and `undetermined` is never read as granted. Only
`list_active_sessions` (Sessions.TerminateSession), `get_certificate_status`
(Certificate.Manage) and `scan_host_logs` (Global.Diagnostics) need more than vCenter's
Read-Only role. The three vSphere Automation REST tools are always `undetermined`: what
authorizes them (vLCM, appliance) is not a privilege this check can ask about. **Typical response tokens**: ~170 for one tool, ~430 for all.

### Alarm/Event `suggested_actions` example

`get_alarms` and `get_events` results include a `suggested_actions` list — each
item is a ready-to-use hint pointing to the correct companion skill and tool:

```json
{
  "alarm_name": "VM CPU Ready High",
  "entity_name": "prod-db-01",
  "suggested_actions": [
    "vmware-aiops: acknowledge_vcenter_alarm(entity_name='prod-db-01', alarm_name='VM CPU Ready High')",
    "vmware-aiops: reset_vcenter_alarm(entity_name='prod-db-01', alarm_name='VM CPU Ready High')"
  ]
}
```

### Monitored Event Types

| Category | Events |
|----------|--------|
| VM Failures | `VmFailedToPowerOnEvent`, `VmDiskFailedEvent`, `VmFailoverFailed` |
| Host Issues | `HostConnectionLostEvent`, `HostShutdownEvent`, `HostIpChangedEvent` |
| Storage | `DatastoreCapacityIncreasedEvent`, SCSI high latency |
| HA/DRS | `DasHostFailedEvent`, `DrsVmMigratedEvent`, `DrsSoftRuleViolationEvent` |
| Auth | `UserLoginSessionEvent`, `BadUsernameSessionEvent` |

## 2b. Migration assessment — readiness, dependencies, waves

`get_migration_assessment` (CLI `migration assess`) returns `summary`, `waves`, `coverage_gaps`, `notes` and `waves_note`. `vms`, `blocker_findings` and `dependencies` are `null` unless `include_details=True`. `list_migration_candidates` (CLI `migration candidates`) returns a **top-N** list envelope with `counts` and rows ordered blocked → unmeasured → ready; `truncated`/`total`/`hint` say how to see the rest (raise `limit` or narrow with filters — there is no offset paging).

Readiness is one of `blocked` / `unmeasured` / `ready`. `ready` means every required property was read and no blocker was found; it is **not** a guest-OS or target-platform compatibility guarantee. `vim.VirtualMachine.snapshot` is optional: an absent snapshot key means no snapshots (checked zero), while a returned `SnapshotInfo` with an unreadable root list is `unmeasured`. Attention-only findings (old hardware version) never change readiness. `blocker_counts` counts unique VMs per kind, not devices.

Dependencies are `L1_declarative` only (vApp, enabled DRS VM-VM affinity). Anti-affinity, VM-host rules and disabled rules are reported but do not connect. VM-host rule members are resolved from the `VmGroup` named by `vmGroupName`; an unresolved group is a `drs_rule_members_unresolved` gap, never a silent skip. An unreadable DRS rule set, an unclassified rule type or a rule crossing the scope lifts ready VMs to `unmeasured`. `l2_network_traffic` is always a gap. NSX/AVI/Aria/VKS, guest-OS support and target profiles are explicit gaps, never silent passes. Waves keep dependency components atomic and put blocked components last; a component over `max_vms_per_wave` stays whole and is flagged.

`destination` writes self-contained HTML plus CSV files (VM, blocker, dependency, wave, coverage gaps). CSV keeps unmeasured rows and prefixes formula-leading cells. Read-only refers to vSphere: writing these local files is an explicit opt-in host side effect, and no vSphere object is modified. **Typical response tokens**: ~500 summary; details scale with VM count.

## 2c. HyperArmor deployment summary (optional)

`get_hyperarmor_deployment_summary` (CLI `hyperarmor-summary --target <alias>`) reads a stored deployment summary from one configured HyperArmor Console. It does not contact vCenter or ESXi. Configuration and failure semantics: [`hyperarmor.md`](hyperarmor.md).

| Aspect | Detail |
|--------|--------|
| Route | One fixed `GET /api/v1/deployment/summary`; no user-supplied path, query or method |
| Config | An explicit `hyperarmor_consoles` alias with `url` (https), `ca_file`, `token_env` and `environment`; the alias must not collide with a `targets:` name |
| Credential | Bearer token read at call time from `token_env`; empty or CR/LF-containing values are rejected; the token is never echoed in a result or error |
| TLS | Verification uses `ca_file`; `trust_env=False` (ambient proxy variables ignored); redirects refused |
| Output | Counts only: totals for hypervisors, agent rollout, enrollment and inventory, plus `outOfScopeHypervisors`, `staleInventoryExcluded`, `asOf` and `inventoryFreshnessMinutes`. Per-console `rows` are dropped |
| Freshness | `summaryFreshness` is always `unknown`; `summaryAgeSeconds` is derived from the local clock versus `asOf` and is `null` for a future timestamp, so inventory freshness is not asserted as a summary SLA |
| Errors | Fixed codes: `AUTHORIZATION_DENIED`, `SERVICE_ERROR`, `INVALID_RESPONSE`, `RESPONSE_TOO_LARGE`, `TIMEOUT`; a bad alias/config is `INVALID_CONFIGURATION` |
| Limits | 15 s timeout; 1 MiB response cap; one request, no retry, no redirect |
| Verification | Not validated against a real HyperArmor Console; Linux, stdio, a real CA chain and real responses are unverified |

**Typical response tokens**: ~200–400, independent of fleet size because only aggregate counts are returned.

## 3. VM Info & Snapshot List

| Feature | Details |
|---------|---------|
| VM Info | Name, power state, guest OS, CPU, memory, IP, VMware Tools, disks, NICs, `folder_path` |
| Snapshot List | List existing snapshots with name and creation time (no create/revert/delete) — CLI `vm snapshot-list`, MCP tool `list_vm_snapshots` |
| Backup Window | How long backups held a snapshot open on a VM, from vCenter task history — CLI `snapshots backup-window`, MCP tool `get_vm_backup_snapshot_history`. A lower bound on the backup job, never its official duration |

## 4. Scheduled Scanning & Notifications

| Feature | Details |
|---------|---------|
| Daemon | APScheduler-based, configurable interval (default 15 min) |
| Multi-target Scan | Sequentially scan all configured vCenter/ESXi targets |
| Scan Content | Each cycle: triggered alarms, vCenter events from the last `lookback_hours`, and new lines in the ESXi host logs `hostd`, `vmkernel`, `vpxa` |
| Host Logs | Read incrementally: each line is reported once per daemon run (a restart re-reads each log's last 500 lines once). A rotated log, or more than 500 new lines between cycles, adds an `info` row. Needs `Global.Diagnostics` (not in vCenter's Read-Only role); an unreadable log becomes an `info` row with the reason |
| Log Analysis | Host-log lines matching error, fail, critical, panic, lost access, cannot, timeout, refused, corrupt — critical/panic/corrupt lines are `critical`, the rest `warning` |
| Webhook | Slack, Discord, or any HTTP endpoint. Every critical issue and every alarm/event warning; host-log warnings stay in `scan.log`; `info` rows are never sent |
| Cycle Summary | One line per cycle: findings (and how many were sent), unreadable host logs, logs with unscanned lines, failed passes; `Scan INCOMPLETE` if any pass failed or a target could not be reached |

## Safety Features

| Feature | Details |
|---------|---------|
| Code-Level Isolation | Independent repository — zero destructive functions in codebase, gated by an AST allowlist over every vSphere call |
| Audit Trail | MCP tool calls and every CLI command that reaches vCenter logged to `~/.vmware/audit.db` (SQLite WAL, via vmware-policy); CLI queries also append to `~/.vmware-monitor/audit.log` (JSON Lines) |
| Password Protection | `.env` file loading with permission check (warn if not 600) |
| SSL Self-signed Support | `verify_ssl: false` — **only** for ESXi hosts with self-signed certificates in isolated lab/home environments. Production environments should use CA-signed certificates with full TLS verification enabled. |

## FORBIDDEN Operations — DO NOT EXIST IN CODEBASE

These operations are **not** performed by this skill — no code path here does them, and the allowlist gate fails if one is added:

- `vm power-on/off`, `vm reset`, `vm suspend`
- `vm create/delete/reconfigure`
- `vm snapshot-create/revert/delete`
- `vm clone/migrate`

Direct users to **VMware-AIops** (`uv tool install vmware-aiops`) for these.

## Version Compatibility

| vSphere / VCF Version | Support | Notes |
|----------------|---------|-------|
| VCF 9.1 / vSphere 9.1 | ✅ Full | Released 2026-05-12. pyVmomi `<10.0` resolves and connects via SOAP. |
| VCF 9.0 / vSphere 9.0 | ✅ Full | pyVmomi 8.0.3+ connects against vSphere 9 SOAP API. |
| 8.0 / 8.0U1-U3 | Full | pyVmomi 8.0.3+ |
| 7.0 / 7.0U1-U3 | Full | All read-only APIs supported |
| 6.7 | Compatible | Backward-compatible, tested |
| 6.5 | Compatible | Backward-compatible, tested |

> pyVmomi auto-negotiates the API version during SOAP handshake — no manual configuration needed.

### Interactive host-log selection

`scan_host_logs(log_keys=["hostd", "vobd"])` selects only those diagnostic keys;
CLI: repeat `--log-key`. Omit the selection for hostd/vmkernel/vpxa. Select 1–16
distinct keys, each 1–64 ASCII characters, starting with a letter and then letters,
digits, `_`, `.`, or `-`. Paths, duplicates and empty selections are rejected.
Availability is target-specific: an unsupported key produces `logs_unavailable`,
not an all-clear result or a fallback to other logs. The envelope includes
`log_keys` even when no trouble pattern matches. The daemon retains its defaults.
