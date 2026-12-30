## v2.8.0 (2026-12-29) — Local deployment evidence and bounded investigation

- Accept internal hyphens in plugin privilege IDs when validating selected-object
  requests and enumerated role definitions; malformed IDs still remain unknown/refused.
- 插件权限 ID 校验支持段内连字符；保留逐对象权限结果及畸形输入的 unknown/拒绝。

- Add selected-vCenter-object/current-session permission diagnostics and separately
  sourced endpoint observations, with unchanged root diagnostics and Policy/audit.
  Invalid session/partial responses remain unknown; no permission or network mutation.
- 新增选定vCenter对象/当前会话权限及有来源端点观察，保留root诊断与Policy/审计；
  失效会话/缺响应保持unknown，不改权限/网络。详情见docs/security-access.md/-CN.md。

- Add an independent local deployment-check entry and explicit prebind startup
  evidence export; Policy >=1.27.0 required, serialized evidence stays
  historical/unknown-current. See docs/deployment-check.md.
- 新增独立本地部署预检与显式绑定前证据导出，需 Policy >=1.27.0；序列化重读保持历史观察/
  当前 unknown。说明见 docs/deployment-check-CN.md。

- Show existing CLI Policy denials as a redacted, sanitized reason and optional
  literal rule name with exit code 1, without a traceback; keep the existing guard
  and single denied audit row.
- CLI 既有 Policy 拒绝显示脱敏、消毒后的原因及可选字面规则名，退出码为 1，
  不显示 traceback；保留原 guard 与唯一 denied 审计行。

- Retain native event IDs, UTC basis, object references and typed permission/logon facts.
- 保留原生事件ID、UTC基准、对象引用及授权/登录结构化事实。

Clarify that Aria retained alert pagination does not establish full historical
or cancellation-event coverage. A missing host tool describes this run's
access gap; environment product deployment needs separate evidence.

中文：明确 Aria 保留告警的分页无法证明完整历史或取消事件覆盖；宿主缺少工具只描述
本次访问缺口，环境产品部署需另有证据。


The alarm tool description and investigation guidance distinguish current active alarms from historical coverage.

中文：告警工具描述和调查指引区分当前活动告警与历史覆盖。

- Prepare the bounded session-cleanup worker before stop signals are installed; a stop while the main thread holds Python's thread registry lock still runs atexit callbacks. Keep the existing 5-second cleanup deadline and add a deterministic lock-held regression.
- 提前准备会话清理线程，避免停止信号打断线程登记临界区时无法运行退出回调；保持原 5 秒清理期限，并补充确定性回归。

Requires vmware-policy>=1.27.0,<2.0 for the deployment preflight API. Retain selected-VM windows, safe event formatting and typed source/identity facts. Existing Windows/local regression results are reused by exact source; final-version installation and package checks are separate. New selected-object permission reporting remains outside this release. Restricted roles, TLS negatives and real backend coverage retain their existing gaps.

中文：部署预检 API 最低依赖 vmware-policy>=1.27.0,<2.0；保留所选 VM 时间窗、事件安全展示与结构化来源/身份。按准确源码复用既有 Windows/本地回归，最终版本安装及产物另核。本版不含待验逐对象权限报告；受限角色、TLS 负例及真实后端覆盖继续保留原缺项。

## v2.7.0 (2026-12-13)

Add migration assessment and read-only HyperArmor summaries; preserve explicit snapshot read failures as unmeasured and treat zero-host patch compliance as unknown.

Requires vmware-policy>=1.26.0 so installation uses the validated shared contracts.

Validation details and remaining device/SDK limits are retained in the following entries. Local synthetic checks do not establish new live backend compatibility.

## v2.6.5 — Event, VM investigation and capacity reporting corrections

Show event objects with safe terminal formatting and fallback names; classify successful DRS migrations as informational. Report thin-provisioned capacity as context while flagging high actual utilization separately from vCenter alarms.

VM investigation now queries only the selected VM’s event history, retaining related infrastructure state and alarms as context. Unrelated host hardware sensor events no longer populate the VM timeline.

中文：VM 调查时间线仅查询所选虚拟机的事件，保留关联基础设施状态和告警，避免主机硬件状态事件混入；修正事件对象显示和 DRS 成功迁移分级；薄置备容量作为上下文，实际占用告警与 vCenter 告警分开。

## v2.6.1 — Security documentation and Gemini extension packaging

Released 2026-11-09.

Clarify actual capability, credential, local-write and transport boundaries where applicable.
Pin documented setup/fallback tools and make credential examples owner-only before writing,
without overwriting existing files. Runtime permissions, TLS defaults and approval behavior are unchanged.
These edits do not establish a new ClawHub scan verdict.

Add the root Gemini CLI extension manifest and discovery metadata, using the existing canonical skill and exact MCP package version. No duplicate skill entrypoint is introduced.

Include the validated container packaging corrections for local stdio/catalog use; this release does not claim live vCenter authentication through Docker Toolkit.

Runtime infrastructure operations, permissions, TLS defaults and confirmation behavior are unchanged. No new vSphere/VCF 9.x or live product compatibility is claimed. ClawHub skill and bundle verdicts are checked separately after publication; documentation corrections are not a clean-scan claim.

## v2.6.2 (2026-11-10) — Split MCP registration and CLI reporting modules

Separate MCP inventory/health/runtime registrations, CLI inventory callbacks, report rendering and event normalization. Preserve one shared server/connection/Policy runtime, legacy Python import paths, exact tool metadata and registration order. Retain unknown event and coverage semantics.

Validation: existing suites, complete CLI/MCP surface comparison, structural guard checks and security scanning; exact results are retained in the private release record. Live 9.1/Supervisor, PAIS, NSX and Horizon validation is not established by synthetic tests.

中文：本轮修复和重构范围见上述说明；保留既有 Policy、审计及确认门。合成测试不代表 9.1/Supervisor、PAIS、NSX 或 Horizon 正向真机验证。

## v2.6.0 — endpoint evidence, selected logs and governed background scans (2026-11-08)

* Update public author/project contact metadata to `zhouwei008@gmail.com`.

### endpoint and selected-log evidence
- Health summaries include sanitized endpoint API type, version and build,
  distinct from ESXi inventory; unavailable metadata preserves health evidence.
- MCP `scan_host_logs(log_keys=[...])` and repeatable CLI `scan logs --log-key`
  select bounded diagnostic identifiers. Defaults remain unchanged; unsupported
  keys remain visible coverage gaps and the envelope records the selected keys.

### background scan policy and audit
* Scheduled target scans and webhook sends now check Policy and write minimal unified audit records with the daemon surface. Partial scans, policy denials and interruptions are recorded truthfully; unchanged failures are deduplicated until recovery or a changed outcome.
* Audit summaries exclude notification endpoints and log text. Connection errors sent as notifications and webhook transport/status logs no longer quote raw errors or response bodies that may contain credentials.

### preserve host, log-time and patch evidence
* The vCenter REST client now honors system proxy bypass rules for the configured origin while preserving TLS verification and CA environment settings.

* Host investigation collects and returns the exact ESXi build, with null for an unreadable build.
* Ungrouped host-log findings use the original log timestamp for `time`, retain null when it is absent, and report scan time separately as `observed_at`.
* Patch compliance and last-apply results retain sanitized nested base-image and component metadata, with explicit markers for omitted size/depth limits.


## v2.5.0 — MCP Apps cluster health view (2026-11-01)

* `get_cluster_health_summary` now advertises a self-contained MCP Apps `ui://` resource. Supporting hosts can display a cluster dashboard and call read-only `investigate_host` / `investigate_datastore` through the ordinary MCP tool path; other hosts receive unchanged tool output. The page loads no remote assets and writes vSphere strings as text.
* Verified the resource, tool metadata, real summary data and a host drill-down through the production loopback HTTP transport against a lab vCenter. All calls reached the temporary central audit database. Visual rendering in a current third-party host has not been verified in this round.

## v2.4.3 — sensor evidence scope (2026-11-01)

* `get_host_sensors` adds `interpretation_note` when sensor rows exist. A red
  aggregate memory sensor is a reported health condition, not evidence of a
  specific DIMM/slot, ECC errors, or imminent host failure. Sensor rows and
  read behavior are unchanged. Reported by @juanpf-ha in the
  [organization discussion](https://github.com/orgs/vmware-skills/discussions/43).

## v2.4.2 — an unreadable host is not down; a login refused for lack of a role says so (2026-10-19)

Found on a vCenter 8.0.3 lab with two restricted SSO accounts (follow-up to AIops#47).

* **A host this account cannot read is no longer reported as down.** An account with Read-only on one VM sees that
  VM's host by name only: `runtime.connectionState` reads `None`. `get_cluster_health_summary` ranked it
  `host_down` / critical ("host None") and `get_cross_vcenter_attention` put it first. It is now counted in
  `hosts_unreadable`, raises a warning issue `host_unreadable` (ranked after a real outage), and moves the row to
  WARN (unknown is not OK either). Every surface shows "(N unreadable)": cluster card (amber, not red), totals strip,
  attention cards and totals, and the CLI lines.
* **`get_ntp_status` no longer calls an unreadable host unreachable.** Instead of "vCenter cannot reach this host
  ... reconnect", the row has `reachable: null`, with `hosts_unreadable` and `unreadable_note` in the result.
  `inventory hosts` colours an unreadable state yellow, not red.
* **A login vCenter refuses with `NoPermission` gets the role error, not the raw fault.** For an account with no
  permission anywhere, vCenter refuses the login itself (`System.View` on the root folder), so the 2.3.1 post-login
  check never ran and `doctor`/MCP showed the raw fault with a connectivity hint. It now raises the no-role error:
  the "no vSphere role / Global Permissions" remedy only for a vCenter target and `System.View`; an ESXi target or
  another privilege gets a neutral text naming the (sanitized) privilege. A wrong password (`InvalidLogin`) is
  unchanged.

## v2.4.1 — fixes from real-hardware testing (2026-10-17)

* **`get_vm_backup_snapshot_history` on a standalone ESXi host answers instead of failing.** Its error handler named
  `vim.fault.InvalidArgument`, a class pyVmomi does not have, so every call on ESXi ended in
  `AttributeError: operation failed.`. ESXi keeps no queryable task history; the tool now says so in
  `history_unavailable` and points at the vCenter that manages the host.
* **`list_active_tasks` with `limit` keeps the newest tasks.** It kept the oldest (57 tasks, `limit=40` dropped the 17
  newest). Running and queued tasks come first, then newest first.
* **`get_datastore_capacity`'s `view_note` no longer blames a vCenter/ESXi gap on different VMs alone.** On the test
  lab both listed the same 10 VMs and still reported different uncommitted space; the note now says how to tell the
  two cases apart (`vm_count`).
* **`list_all_clusters` rows carry the cluster `moid`** (also a CLI column), the id the vLCM tools take and their
  errors send you to look up.
* Error hints: `doctor` is suggested for connection, credential and proxy problems, not for a name that does not
  resolve or a bad argument. A reverse proxy answering HTML on the REST session call is named as such. Messages
  name MCP tools and parameters, with the CLI form in brackets.
* Gate: every pyVmomi class named in an `except` clause or `isinstance()` must exist (family smoke).

## v2.4.0 — roles for network callers (HLD §18)

* Declares the role metadata vmware-policy ≥ 1.24.0 needs to apply **roles** to this server over HTTPS
  (HLD §18): how a missing target resolves. With an older vmware-policy nothing changes. Once an operator runs
  `vmware-audit roles enable`, a token's role decides which tools and targets it may use here; a refused call is
  audited as `denied`. See vmware-policy's README, "Roles for network callers".
* A target-limited role is checked against the same config the connection uses: the copy the server's connection manager loaded on its first connection. Edit `config.yaml` and restart for both to see the change.
* README and setup guide: one endpoint for several people or roles.

## v2.3.1 — an account with no vSphere role is named, not passed (AIops#47)

Needs vmware-policy 1.23.0.

* **A login with no vSphere role fails at connect time with the reason.** vCenter accepts the login but shows no
  session for it, and every call then fails with `NotAuthenticated`. The connection is now closed at once and
  `doctor`, the CLI and MCP tools say the account most likely has no vSphere role and to assign one (Read-Only or
  higher). Reported on vCenter 8.0.3; not yet reproduced on our own hardware.
* Refused only when two signals agree: no session, **and** vCenter refuses a view of the root folder
  (`NotAuthenticated` / `NoPermission`). An account scoped to one folder can also show no session, and still
  connects; anything the check cannot read lets the login through.
* The HTML snapshot's skipped-targets row no longer says unread targets are "not included in the status";
  they raise it.
* **`NotAuthenticated` later on names both causes**: the session expired (retry), or the account's role was
  removed. It no longer says "verify connectivity and credentials".
* **`attention` never reports OK for targets it could not read.** Any unread target makes the overall status at
  least WARN, none read makes it CRITICAL, and `totals.status_reason` (shown in the console and HTML) says how
  many targets were not read. A role-less target is listed as unreachable with reason `NoVSphereRoleError`.

## v2.3.0 — calls on one target run side by side; `get_access_info`

Needs vmware-policy 1.22.0.

* **Calls no longer queue behind each other on a shared server.** Served over `--transport https`/`http`,
  calls run side by side with up to `VMWARE_MCP_POOL_SIZE` (default 2) sessions per target; each call holds its
  own session for its whole run, so two calls never share one. Each session is a login on the target. A call
  that finds every session busy waits at most 300 s, then fails with a message saying so. stdio and the CLI
  keep one session per target, as before.
* **New tool `get_access_info`** (CLI `vmware-monitor access-info [--tool X] [--target T]`): which account the
  server uses on a target, and whether it holds the privileges each tool needs. It asks vCenter about its own
  session (System.View is enough). Checked on the root folder: `not_granted_at_root` can still be granted on a
  cluster, folder or VM, and `undetermined` is never read as granted. 33 tools (was 32).

## v2.2.0 — serve MCP over HTTPS

`vmware-monitor mcp` can now serve the network as well as stdio (HLD §16, via vmware-policy 1.21.0):

```bash
vmware-audit token create alice          # once per caller; shown once
vmware-monitor mcp --transport https --host 0.0.0.0 --port 8443 \
    --cert server.pem --key server-key.pem --public-name mcp.example.com
```

Connect a client and manage callers (Claude Code shown; any MCP client with streamable HTTP and custom headers works):

```bash
claude mcp add --transport http vmware-monitor https://mcp.example.com:8443/mcp \
    --header "Authorization: Bearer $VMWARE_MCP_TOKEN"
vmware-audit token list                  # names only
vmware-audit token revoke alice          # refused from its next request, no restart
```

* Every request needs `Authorization: Bearer <token>`; the server will not start without a token, refuses Host or
  Origin values outside `--public-name`, and checks itself (unauthenticated requests must get 401) before it
  binds. `--transport http` binds loopback only, for a TLS-terminating reverse proxy.
* Audit rows record the caller as `token:<name>` and the surface as `mcp-https`. Calls naming different targets
  run in parallel; calls naming no target run one at a time.
* stdio remains the default; the `vmware-monitor-mcp` console script and `python -m` are unchanged.
* Everyone who can reach the endpoint acts with this server's account; run one endpoint per privilege level.
* Requires `vmware-policy>=1.21.0` and `mcp>=1.28`.

## v2.1.0 — `mcp --expose` options; the account is the boundary

`vmware-monitor mcp` accepts the family's new `--expose` / `--allow-write` options (vmware-policy 1.20.0). This server has
no write tools, so `--expose read` offers the same tools as the default; the options exist so every server in the
family can be started the same way. `references/setup-guide.md` now says why the service account must itself be
read-only: an agent with a shell can reach the platform without this skill. Requires `vmware-policy>=1.20.0`.

## v2.0.0 — MCP tools renamed verb-first

**Breaking for MCP clients.** 23 of the 32 MCP tools have new names. The family now follows one naming
convention: the verb comes first (`get_`, `list_`, `find_`, `scan_`, `investigate_`), with a domain word
wherever a bare noun would collide with another skill's tool. The server exposes only the new names — there
are no aliases — so update any prompt, workflow or client config that calls a tool by its old name.

| Old name | New name |
|---|---|
| `active_sessions` | `list_active_sessions` |
| `active_tasks` | `list_active_tasks` |
| `certificate_status` | `get_certificate_status` |
| `cluster_health_summary` | `get_cluster_health_summary` |
| `cluster_last_apply_result` | `get_cluster_last_apply_result` |
| `cluster_patch_compliance` | `get_cluster_patch_compliance` |
| `cross_vcenter_attention` | `get_cross_vcenter_attention` |
| `datastore_capacity` | `get_datastore_capacity` |
| `datastore_investigation_bundle` | `investigate_datastore` |
| `host_investigation_bundle` | `investigate_host` |
| `host_log_scan` | `scan_host_logs` |
| `host_memory_tiering` | `get_host_memory_tiering` |
| `host_performance` | `get_host_performance` |
| `license_status` | `get_license_status` |
| `ntp_status` | `get_ntp_status` |
| `resource_pool_usage` | `get_resource_pool_usage` |
| `snapshot_aging` | `find_aging_snapshots` |
| `vcenter_deployment_size` | `get_vcenter_deployment_size` |
| `vm_backup_snapshot_history` | `get_vm_backup_snapshot_history` |
| `vm_info` | `get_vm_info` |
| `vm_investigation_bundle` | `investigate_vm` |
| `vm_list_snapshots` | `list_vm_snapshots` |
| `vm_performance` | `get_vm_performance` |

Unchanged: `list_virtual_machines`, `list_esxi_hosts`, `list_all_datastores`, `list_all_clusters`,
`list_all_networks`, `get_alarms`, `get_events`, `get_host_sensors`, `get_host_services`.

* **CLI commands are unchanged.** Only the tool name each CLI read records in `~/.vmware/audit.db` (its MCP
  twin's name) moves to the new name, so CLI and MCP rows for the same read still match.
* Parameters, result shapes and annotations are unchanged; the server is still read-only by code.
* Hints that point at vmware-aiops tools now use its 2.0 names (`power_on_vm`, `power_off_vm`,
  `delete_vm_snapshot`).
* Deny rules in `~/.vmware/rules.yaml` written with old names keep working with vmware-policy ≥ 1.18.0 (it
  matches both names); `vmware-audit policy` lists any rule that now matches more.

## v1.16.0 — the MCP instructions name the configured targets

`initialize` hands the client this server's `instructions`, and for a skill whose every tool takes a target that
text is the only place the client learns which targets exist. Until now this one shipped a static description that never named them. The model then
called tools with no target, got whatever the default was, and answered confidently about the wrong system —
measured in vmware-monitor on 2026-09-15, where a standalone ESXi host was the default, so "how many VMs does the
vCenter have" was answered from that host.

The instructions now carry, built from the loaded config on every server start:

* **`Configured targets:`** — each configured target with its host, and which one answers when none is named.
* **`Choosing a target:`** — how to pick one from what the user asked, and to ask rather than guess when the
  request does not say and the targets would answer differently.

**A config that cannot be read is said out loud, not dropped.** On a machine that has not run `init` yet — every
new install — this server now reports `Configured targets: could not be read (FileNotFoundError) — run `vmware-monitor doctor`.` instead of falling silent. A client shown no listing cannot
tell "this skill has no targets worth naming" from "this skill could not read them", and only the first reading
produces a confident answer about a system nobody chose. Only the error's type is included; its text quotes the
config path.

No tool, parameter or result shape changed. A new family gate (`mcp_instructions_name_targets.py`, in
`family_smoke`) probes every server under an empty HOME, so the check runs in the state a new user is in rather
than the one the developer happens to be in.

## v1.15.1 — a stopped server exits even if its logout hangs; `activity tasks` mentions unreadable tasks beside readable ones

Corrections to 1.15.0, from an independent review on 2026-09-15.

**A stopped server exits within five seconds, even if its logout hangs.** 1.15.0 made the server log out when
Claude Code stops it: the first stop signal ignored further stop signals and ran the `atexit` logout. The logout
had no time limit. pyVmomi connects with `httpConnectionTimeout=None`, so a logout to a vCenter that stopped
answering, or one waiting on the SOAP connection lock a tool call held when the signal arrived, kept the server
running and deaf to every further stop signal until something sent SIGKILL. Before 1.15.0, SIGTERM at least
ended it.

* The logout now runs on a worker thread and gets 5 seconds. If it has not finished, the server writes one line
  to stderr without blocking (a full pipe cannot hold the exit) and exits with 128 + signal anyway; vCenter or
  ESXi ends that session when it idles out.
* New test: the real server with stdin held open, an `atexit` callback that blocks for ten minutes, then SIGINT
  and SIGTERM. The server must exit within 15 seconds and say it gave up on the logout. It failed on 1.15.0.
* Lab, on this code: eight conversations against vCenter 8.0.3 and ESXi 8.0.3, including `active_tasks` on both,
  left no session behind; afterwards both session lists held only the counting call's own session.

**`activity tasks` mentions unreadable tasks beside readable ones.** 1.15.0 printed `unreadable_note` only when
no task could be read. With some tasks readable it printed their table and nothing else, which reads as "these
are all the tasks". The note is now printed under the table too. The MCP result was already right.

* `references/cli-reference.md` said `--target` defaults to the first target; it now names `default_target`.

## v1.15.0 — results name the target that answered; unreadable tasks are counted; the server logs out when stopped

Found in real Claude Code conversations against the lab vCenter 8.0.3 and ESXi 8.0.3 on 2026-09-15, then
corrected after two independent reviews the same day.

**Results name the target that answered, and a default can be chosen.** With a standalone ESXi host listed
first in `config.yaml`, every tool called without `target` answered from that host, and nothing in the result
said so: an agent reported "vCenter has 9 VMs" (vCenter has 12) and "no vCenter target is configured". Now:

* `default_target:` in `config.yaml` names the target used when a call names none. Without it the first entry
  is still the default. **A name that is not a configured target is a `ConfigError`**, not a silent fallback.
* The MCP server's instructions list every configured target (name, type, host, which is the default) and ask
  the agent to choose from the question: a vCenter for the environment, clusters or several hosts; the managing
  vCenter for a named ESXi host; a standalone `esxi` target only when asked about that host directly; and to ask
  when it is unclear and the targets would answer differently.
* **Behaviour change:** every dict result from a tool that takes `target` now carries
  `target: {name, type}`. Tool schemas are unchanged. A request for an unknown target name still returns the
  error listing the configured names.

**`active_tasks` counts tasks it cannot read instead of failing.** On the lab ESXi host 11 recent tasks carried a
result type this pyVmomi does not know; reading their `info` raised `KeyError('vslmCatalogChangeResult')` and
the whole tool failed, so "is anything running?" had no answer. Those tasks are now skipped, counted in
`unreadable_tasks` and named in `unreadable_note`, which says an unread task is not an idle one. Only `KeyError`
is skipped: an expired session or a missing privilege raises for every task and stays an error. `activity
tasks` prints the note instead of a green "No tasks.".

Measured in real Claude Code conversations against the lab vCenter 8.0.3 / ESXi 8.0.3 on 2026-09-15:
Claude Code stops a stdio MCP server with SIGINT and then SIGTERM about a millisecond later, with stdin still
open. Python's default SIGTERM ended the server before `atexit`, so the vSphere logout the connection layer
registers never ran and every conversation left its session open — 13 root sessions on one ESXi host and 11
Administrator sessions on vCenter in about eleven minutes.

**The server now logs out when it is stopped.** The first stop signal ignores the rest, runs the `atexit`
callbacks (the `Disconnect`), and exits with status 128 + signal. Raising `SystemExit` from the handler was tried
first and is not enough: the interpreter then waits on the thread reading stdin and hangs without logging out.
The new test starts the real server with stdin held open, completes the MCP handshake and sends the same two
signals; it failed on the `SystemExit` version. After the change, conversations against the lab left no session
behind.

## v1.14.0 — stale alarms re-checked, overlapping targets counted once, version gates without a traceback

Found in a live session against the lab vCenter 8.0.3 on 2026-09-15, then corrected after an independent review
the same day.

**`deployment-size` on a vCenter older than 9.1 is an answer, not a traceback.** On 8.0.3 it printed forty lines of
Rich traceback around an already-written sentence ("requires vCenter 9.1 or newer; this appliance reports
8.0.3.00000"). **Behaviour change:** `vcenter_deployment_size` now returns `available: false` with that `reason` and
`requires: "vCenter 9.1+"`, audited `ok` — the appliance gave a definitive answer. This happens only when a version was
actually read below 9.1. When the version cannot be read the call still raises, with an error that explains the 9.1
floor and makes no claim about the build; a 404 on a 9.1 appliance still raises too. `patch compliance` /
`patch last-apply` with a bad cluster MoID, and `memory tiering` on a pre-8.0U3 target, now print their existing
teaching sentence as one line (exit 1) instead of a traceback. The REST commands against an ESXi target used to print
only "vCenter REST call to /api/session failed (400)."; the message now says these commands need a vCenter target.

**An expired-vCenter-license alarm is checked against the license.** "Expired vCenter Server license" had been red since
2026-06-01 while `infra licenses` showed the vCenter on "vCenter Server 8 Standard" until 2027-06-28, and `health alarms`
said `unknown`: only state-based alarms were re-evaluated. The alarm is event-raised
(`com.vmware.license.VcLicenseExpiredEvent`), and the skill reads the evidence that decides it — the license assigned to
this vCenter, matched by `about.instanceUuid`. A readable, unexpired expiry gives `condition_now: cleared`; an expired
one `holds`; unreadable assignments, no row for this vCenter, or evaluation mode stay `unknown`. License assignments are
read once, and only when such an alarm is present.

**Summary and attention rank cleared alarms last; unknown ones keep their severity.** Alarm issues in `top_issues` now
carry `condition_now` and `acknowledged_days`. A `cleared` alarm is ranked after every other issue and its `detail` says
the condition no longer holds. An `unknown` alarm keeps its severity rank however long ago it was acknowledged — the
first version of this change demoted those, which put a CRITICAL "Host TPM attestation alarm" (acknowledged 196 days
ago) below a warning and, behind ten warnings with `top_n=10`, out of `top_issues`. Its `detail` only notes
"acknowledged N days ago; condition not re-checked". Alarm counts and the overall status still count every alarm
vCenter reports.

**Alarms about the vCenter appliance say so.** "Memory Exhaustion on 192" showed on "Datacenters" — the alarm is vCenter's
own, named after the appliance's short hostname, and it sits on the inventory root. Alarms raised by
`vim.event.ResourceExhaustionStatusChangedEvent` or `com.vmware.vc.system.RootPasswordExpiredEvent` are recognised
from the definition, never the name. `get_alarms` rows gain `object_label` (e.g. `vCenter appliance 192.168.60.16`,
from the definition's `_sourcehost_`; null otherwise) and `health alarms` shows it. **Behaviour change:** in
`cluster_health_summary` / `cross_vcenter_attention` `top_issues`, `object` is that label instead of "Datacenters".
`entity_name` in `get_alarms` is unchanged, since vmware-aiops resolves it.

**`attention` counts an overlapping host once and an ESXi target as an ESXi target.** With `home-vcenter` and
`home-esxi` (a host that vCenter manages) configured, the header said "2 vCenters · 3/3 hosts" and datastore1 was
listed twice. Endpoint type is read from `about.apiType`: `totals` gains `esxi_targets` and `unidentified_targets`, and
`vcenters` counts vCenters only. Each `targets` row gains `endpoint` and `shared_hosts`. A host is identified by
`summary.hardware.uuid` and counted once when it is an ESXi target that a single vCenter target also reports (not
applied under `cluster_filter`). A UUID seen on two hosts of one target, on hosts of two vCenter targets, or a known
SMBIOS placeholder (`03000200-0400-0500-0006-000700080009`, all zeros, all f) is not an identity, so distinct white-box
hosts are not folded together. A datastore issue is merged only across that same real overlap, matched by
`summary.url` (vCenter and the host spell it `ds:///vmfs/volumes/<id>/` and `/vmfs/volumes/<id>`): the vCenter's issue is
kept and the ESXi view's own figure appears under `also_seen_via`. Two vCenters sharing an NFS datastore keep both
issues. The CLI header reads "1 vCenter, 1 ESXi target" and the table is titled "Targets", with a Type column.

**`capacity datastores` says whose figure it is.** datastore1 read 1734.0 GB provisioned through vCenter and 1094.9 GB
through the ESXi host that mounts it. Investigated through the skill: vCenter lists 11 VMs on that host and datastore,
the host 9. The two extra are powered-off VMs vCenter still holds and the host does not have registered — "VMware
vCenter Server" (orphaned, 17 thin disks, ~587 GB) and "linux-hermers" (25 GB). Each endpoint sums provisioned space over
the VMs it has registered; both figures are right, so the formula is unchanged. `datastore_capacity` gains `view` and
`view_note` in the envelope and `vm_count` and `vms_not_connected` (null when unreadable) per row; the CLI shows the
view, a VMs column and any VM not reported as connected.

**`perf vms` shows ballooned and swapped memory and names its memory counter.** Broadcom KB 430034's first check for
vCenter appliance memory exhaustion is ballooning, and the table had no column for it. `vm_performance` rows gain
`mem_ballooned_mb` (`mem.vmmemctl.average`) and `mem_swapped_mb` (`mem.swapped.average`), and the envelope gains
`counters`, naming the counter behind every field. "Mem %" is `mem.usage.average` — active guest memory, not consumed;
the CLI column is now "Active mem %", with Balloon MB and Swap MB columns. On the lab every VM, the vCSA included, read 0.

**Each surface names its own next step.** `attention` / `summary` told the operator `vmware-monitor get_alarms`, which
is not a command. **Behaviour change:** `drilldown` in `top_issues` now names only MCP tools (e.g. `get_alarms for
detail`, `host_performance, then datastore_capacity`); the terminal and the HTML snapshots name CLI commands
(`vmware-monitor health alarms`). Both are checked against the live tool registry and the command tree. The top-issues
table is four columns (object over cluster, problem over next step), so nothing is cut at 80 columns.

Investigated, not changed: "Root user password expired." shows triggered 2026-06-28 and acknowledged 2026-06-04. The
raw `triggeredAlarmState` carries exactly those values; vCenter re-triggered the alarm and kept the older
acknowledgement.

## v1.13.1 — CLI reads are audited

No CLI read wrote `~/.vmware/audit.db` — only MCP calls and CLI writes (`@guarded`) did. A live
`vmware-aria resource list` left the audit row count unchanged while the same read over MCP added a row.

Every CLI command that reaches vCenter now passes the same `guard()` as its MCP twin and writes one
audit row under that tool's name (35 commands, `@audited`). Commands that reach nothing remote say so, with a reason (6, `@cli_local`).
A family gate now fails any CLI command that declares none of `@guarded` / `@audited` / `@cli_local`.

**Behaviour change:** a deny rule in `~/.vmware/rules.yaml` whose `operations` name a read tool now stops
that CLI command too, as it already stopped the MCP call.

Not yet covered: scans run by `daemon start` are not audited per scan.

Docs that said only MCP calls (or only CLI writes) reach `audit.db` are corrected.

Requires `vmware-policy>=1.15.0`.

## v1.13.0 — why a host has no sensors, hosts on different time sources, over-committed datastores in the summary

**`health sensors` says why a host reports none.** On the lab vCenter 8.0.3 it printed "No hardware sensor data
available." in green. `health services` showed the reason: the CIM Server (`sfcbd-watchdog`) was set to start and not
running, and ESXi reads hardware sensors through it. `get_host_sensors` now lists every connected host with no sensors
in `hosts_without_sensors`, with `cim_server_running` and `cim_server_policy` (null when the service list could not be
read), and `sensors_note` explains each: stopped CIM Server, or CIM running with nothing to supply sensors (usually no
BMC/IPMI device). A host vCenter cannot reach is not listed — its sensors were not read. The CLI prints the note in
yellow instead of a green "no data" line.

**`infra ntp` notices hosts on different time sources.** Both lab hosts were healthy, one synchronising from
192.168.60.74 and the other from pool.ntp.org. `ntp_status` now carries `ntp_sources_consistent` — false when hosts
with servers configured use different ones (compared as sets, case-insensitively), with `ntp_sources_note` naming which
host uses which servers; null when fewer than two hosts have servers to compare. The CLI prints the note.

**The health summary names an over-committed datastore.** datastore1 was thin-provisioned to 216.5% of its 803.2 GB,
red in `capacity datastores`, and `summary` listed six issues without it. The summary reads datastores in one more
batched pass and raises a `capacity` issue (`scope: datastore`) above 100% — the same line the capacity view colours
red, now one constant (`DATASTORE_OVERCOMMIT_WARN_PCT`) for both. The issue is attributed to the cluster of a host that
mounts the datastore (a mount record marked not mounted does not count), or to the standalone row, and it moves that
row's `status` to at least `warn` with the reason in `attention` — so the header, the row and the HTML card agree with
the issue list. The mount list is read only for over-committed datastores; a shared datastore carries one record per
host. If the datastore read fails, the summary still returns everything else with one warning issue saying datastore
over-commit could not be read, instead of failing.

`hosts_without_sensors` keeps at most 50 rows (`hosts_without_sensors_total` has the count), and both notes name at
most ten hosts per group, so a fleet with the CIM Server stopped everywhere is one sentence. A failed service read no
longer loses the sensor rows already read: every CIM state is reported unknown.

## v1.12.0 — alarms say whether they still hold; events newest-first, by window, ranked by their real names

**`license_status` says which license each asset is assigned.** The lab vCenter showed "Expired
vCenter Server license" while the inventory listed only licenses valid until 2027-06-28, and the tool
could not say whether an asset still ran on an expired key — it reported the inventory only.
`assignments` now lists, from `LicenseAssignmentManager.QueryAssignedLicenses` (System.View), the
asset, its kind (vcenter / host / cluster), license name, edition, expiration and `expired`;
`assignments_expired_note` names assets on an expired license. On the lab the vCenter is on "vCenter
Server 8 Standard" until 2027-06-28, so that alarm is historical. When assignments cannot be read,
`assignments` is `null` with `assignments_note`, never an empty list. License keys are never returned.
`infra licenses` prints an "Assigned to" table.

**Sessions tell people from vCenter's own services, and name the client.** On the lab
`activity sessions` listed 33 sessions; 24 were vCenter's SSO solution users
(`vpxd-extension-<machine id>`, `vpxd-svcs-user-…`, `sps-…`, `vsphere-webclient-…`, `vmware-vsm-…`),
burying the nine that answer "who is logged in". Those are now folded by default into
`service_sessions` (count per account) with a `service_note`; `include_service`
(`--include-service`) lists them. Recognition uses the solution-user naming convention — a service
name followed by the machine UUID — because `extensionSession` was False on every session. Rows gain
`user_agent`, `call_count` and `kind`, so six `Administrator` sessions from one IP read as Aria's
adapter (`VMware vim-java`) rather than six people.

**`host_log_scan` groups its findings, ranks them by the log's own level, and has a CLI.** One call
on the lab returned 353 rows (~150 KB), all `warning` — informational `In(166)` lines that merely
contain "timeout" included — and 195 of them one statistics-provider line with a different process
id. Findings now take their severity from the level ESXi wrote on the line (a critical keyword still
wins) and carry `log_level` and `log_time`; the tool groups them by pattern per log by default
(`count`, `hosts`, `first_seen` / `last_seen`, one `sample`, `lines_matched` overall), with
`group=false` for raw rows. New `vmware-monitor scan logs [--host] [--lines] [--raw]`. The daemon keeps
reading raw rows; an `In`-level line is now `info`, so it no longer counts as a warning there.

**`scan now` no longer crashes on the first event it finds.** Scanner messages carry `[VSPHERE_EVENT]`
markers that the terminal renderer read as markup and rejected. Unseen until now because the event scan
never matched a real event.

**Event ranking, suggestions and the daemon's event scan work on a real vCenter.** The sets that
rank events (`CRITICAL_EVENTS`, `WARNING_EVENTS`, `INFO_EVENTS`), the routine set and the suggestion
map are written as bare class names (`HostConnectionLostEvent`); a real pyVmomi event's class is named
`vim.event.HostConnectionLostEvent`, so on a live vCenter none of them ever matched. Every
investigation-timeline row was `INFO` — a host that stopped responding included —; `get_events` never
applied the skill's own judgement (a `HostShutdownEvent` is critical, not vCenter's "info") or attached a
`suggested_action`; and the daemon's event scan, which keeps only critical and warning events, reported a
quiet estate. Found on the lab vCenter 8.0.3 while adding routine-event folding, which did not fold
either. Every earlier test used stand-ins whose class name was the bare name; the new ones use real
pyVmomi event objects. Type names in the output are unchanged.

**Events for a chosen window, and routine logins folded.** `get_events` / `health events` take
`start` / `end` (ISO 8601; `--start` / `--end`), so "what happened on 2026-09-03?" can be asked
instead of only "the last N hours"; `window` echoes what was queried and a bad or reversed window is
refused with the expected format. Routine `UserLoginSessionEvent` / `UserLogoutSessionEvent` — on
the lab, one local agent every five minutes, nearly all of 1174 events in 48 h — are folded by default
and counted in `routine_folded` with a `routine_note`; `include_routine` (`--include-routine`) lists
them. Failed logins are never folded. The investigation bundles fold them too and say how many: the
50-row timeline of `investigate vm test-llm` held 50 host logins and no event of the VM.

**Alarms say whether their condition still holds.** vCenter keeps an alarm triggered until it is
reset. "Host connection and power state" stayed red for eleven days on a lab host that was
connected and running VMs, and nothing in `get_alarms` / `health alarms` could tell it from a live
alarm. Each row now carries `condition_now`: the state parts of the alarm definition are
re-evaluated against the object's current properties (`holds`), found false (`cleared`, with a
`condition_note` naming the property and its value, and the reset as the first suggested action),
or left `unknown` — event- and metric-based alarms are never guessed at, and an unreadable
property is unknown, not cleared. `stale_alarms` counts the cleared rows. Definitions and
properties are read in one batched call per type. Rows also carry `acknowledged_by` and
`acknowledged_at`; the CLI table shows both and the verdict, and prints the stale note.

**Event reads return the newest events — they returned the oldest.** `get_events` /
`health events` and the three investigation bundles read events with `QueryEvents`, which on
vCenter returns at most 1000 events and they are the **oldest** 1000 in the window (measured on
vCenter 8.0.3). A busy 24 h window came back as the previous afternoon, the latest 16 hours
missing, with nothing saying so; the bundles' "newest-first" timeline was newest-first within a
week-old slice. Events are now read through an event history collector, newest first: the latest
page, then older pages back to 5000 events. When more matched, `get_events` sets
`read_truncated: true` and `read_note` says how far back the read got; the bundles add
`timeline_note` ("Showing the newest 50 of 617 events in the last 24h", and which scopes stopped
at 5000). The CLI prints both. Live on the same vCenter: the 24 h read went from 1000 events
ending at 22:28 the day before to 3047 ending at the current minute; 168 h reads the newest 5000
and says so.

**A standalone ESXi now has an event timeline.** It refuses `QueryEvents`
(`vmodl.fault.NotImplemented`) but serves the collector: 613 events in 24 h on a live 8.0.3 host,
where the bundle used to say the endpoint "does not serve event history". Its datastore scope still
cannot be filtered (`vmodl.fault.InvalidType`); that scope is now reported as unreadable instead of
failing the whole host bundle, which the first version of this change did on the live host.

**`cluster_health_summary` no longer warns about HA on hosts that are in no cluster.** On a
vCenter with two standalone hosts it reported "HA disabled on a multi-host cluster" against the
`(standalone hosts)` row, and raised that row to `warn` on that alone. vSphere HA is a cluster
setting, so the rule now applies only to real clusters; a multi-host cluster with HA off still
warns. AIops's delegated summary gets the same fix. Verified live on vCenter 8.0.3: the focus list
went from 7 issues to 6, and the only one dropped was the HA warning.

**HA and DRS read `n/a`, not OFF, on the rows that have no cluster.** The `(standalone hosts)` and
`(vCenter-level)` rows showed HA in red as OFF, which says a setting was turned off that does not
exist for them. Their `ha_enabled` and `drs_enabled` are now `null` in the tool's output and show as
`n/a` in the terminal table and the HTML snapshot; real clusters still report `true`/`false`. A
consumer that read those two fields as booleans on every row now gets `null` on these two rows.

## v1.11.3 — host_log_scan reads host logs, for the first time

**`host_log_scan` never read a line, from v0.1.0 until now.** It called `BrowseDiagnosticLog`
on the host's `configManager.diagnosticSystem`, which has no such method; the `AttributeError`
was swallowed and every host reported "checked, nothing found" — the daemon's host-log pass too.
It now reads through `content.diagnosticManager` (naming the host through vCenter, not on a
standalone ESXi). Verified live on vCenter 8.0.3 and standalone ESXi 8.0.3: 131 and 129 findings
where the old code returned none. A log that cannot be read is listed in `logs_unavailable` with
the reason, and a WARNING naming the host, log and fault goes to the server log. Only vSphere
faults and connection errors count as "could not be read": a bug in the scanner now raises
instead of being filed as one more unreadable log, which is how the original bug stayed hidden.
The tool still reads the last `lines` lines of each log on every call; a `host_name` that matches
no host now returns an error pointing at `list_esxi_hosts` instead of an empty, clean-looking
result, and `lines` below 1 is refused.

**The daemon reports each host-log line once, and pages only critical ones.** With the scanner
reading for real, every 15-minute cycle re-read the last 500 lines of each log and reported the
same lines again — on one live vCenter 228 matching lines a cycle, 135 of them a single routine
hostd line — and every warning among them went to the webhook. The daemon now remembers, in
process memory, the last line it read of each log (per target, host and log) and reads only what
came after. After a restart, the first cycle reads the last 500 lines again. A log whose line count
went down has rotated: the daemon reads its last 500 lines and writes an `info` row saying lines
written between its previous read and the rotation were not scanned. More than 500 new lines in
one interval: the newest 500 are read and an `info` row says how many were skipped. Host-log
**warnings are written to the scan log only; host-log criticals** (lines containing
critical/panic/corrupt) **still go to the webhook**, as do alarm and event warnings, unchanged. If
you watched host-log warnings in the webhook, read them in the scan log now. The cycle summary
counts findings, unreadable host logs and failed passes separately, and a cycle in which any pass
raised ends with a WARNING "Scan INCOMPLETE" naming the pass — never "all clear".

*With a Read-Only account* (vCenter's Read-Only role lacks `Global.Diagnostics`), no host log can
be read. `host_log_scan` returns empty `items` and one `logs_unavailable` row per host and log
naming that privilege; the daemon writes one `info` row per host and log to the scan log each
cycle and a WARNING per log to its own log, pages nothing for it, and its summary shows the
unreadable count instead of "all clear".

**`cluster_health_summary` counted a standalone host as a cluster.** On a vCenter with one
standalone host and no clusters, `list_all_clusters` said 0 and the summary said 1. The standalone
bucket is still shown; only the cluster tally skips it.

Docs: "read-only" now says exactly what it covers (nothing writes to vSphere; the local files the
skill does write are listed), the webhook no longer claims to send only aggregated metadata (it
sends issue text), and the setup guide lists all 32 tools. This release is also published on
ClawHub as the OpenClaw bundle plugin `@zw008/vmware-monitor`.

**OpenClaw could not show this skill to the model.** `metadata.openclaw.requires` listed
config *file paths* under `requires.config`, which OpenClaw reads as `openclaw.json` keys that
must be truthy — so the skill was "needs setup / not visible to the model" whatever was on disk
(verified on OpenClaw 2026.6.35). `requires.env` named an optional override and `requires.bins`
demanded a CLI that a plugin install (uvx) never has. `requires` is now `anyBins: [<cli>, "uvx"]`;
the variables are still declared, under `optional.env`.

**Install commands in the skill pin this release.** ClawHub reviews SKILL.md and references/,
not the package they install, so an unpinned `uv tool install` vouched for code nobody reviewed.
Every install command for this package in the skill now names this version.

**A config path written as `~/…` now resolves.** Every MCP example config and setup-guide snippet
sets `VMWARE_MONITOR_CONFIG` to `~/.vmware-monitor/config.yaml`, but MCP clients pass env values verbatim and the
path was used unexpanded, so copying the snippet gave "Config file not found" for a file that was
there. `~` is now expanded in the variable and in `--config`.

## v1.11.2 — a dropped connection no longer keeps itself alive

Every `connect()` registered an `atexit` cleanup that closes over the
ServiceInstance, and `atexit` held that closure — and so the SI, its stub and
its socket — until the process exited. Nothing ever unregistered it. A
long-running MCP server that reconnects after each session expiry therefore
pinned one dead connection per reconnect, and at exit would run a `Disconnect`
against every session it had ever opened.

Measured before the fix: 20 evict-and-reconnect cycles left all 20 evicted
ServiceInstance objects reachable. The `id(si)` side stores were correctly down
to one entry throughout — the side-store discipline was never the leak, the
registration was.

`_release_si()` now takes the handler back off at both points that drop a
connection: the eviction inside `connect()` and `disconnect()`. Five repos had
the identical shape, so `family_smoke` gained a gate for it (154 → 155).

Not `WeakKeyDictionary`, which looks like the obvious fix and is a regression:
pyVmomi's `ManagedObject.__eq__` compares moId, class and serverGuid, and every
ServiceInstance carries moId `'ServiceInstance'` with serverGuid `None`. Two
vCenters collapse into one entry — connecting to the second silently hands the
first one's `verify_ssl` to both. Keying by `id()` is right precisely because
it is identity.

## v1.11.1 — the window this does not cover, said out loud

A live 9.1 round settled two things that until now lived only in a report.

**A snapshot creation that is still executing is absent from the reply.** It has
no `completeTime` and a state other than `success`, so it is filtered out before
cycles are built: no cycle, no `unmatched` row, no hint one is coming. That lasts
only the seconds the creation takes, and the reported case landed after it — a
backup whose snapshot already exists *is* reported, as an open cycle. But the
tool description framed this feature as telling you whether a backup is running,
which over-promised by exactly that window. It now says so, and a test drives
`get_backup_snapshot_history` to keep the sentence and the code together.

**`str(state) != "success"` is safe, and now says why.** It has the shape this
family has been burned by three times — a pyVmomi type compared against a bare
string. `vim.TaskInfo.State` subclasses `str`: across 3000 live tasks `str()`
gave the bare `'success'` every time, and `==` held too. An unexplained
comparison of that shape invites someone to "fix" a working one.

Also recorded in the source: the `coverage_note` half of v1.11.0 was *observed*,
not replayed. On the estate that produced the false warning, the same VM at
`days=30` now returns `coverage_note: null` / `window_fully_covered: true`, and
at `days=60` — genuinely partial — still warns.

No behaviour change: comment, docstring and test only.

## v1.11.0 — an open backup is not a failed one

Three findings from a field report on issue #26 — a large vCenter 8.0.3 with
Veeam driving the snapshots, which is the environment this feature was built for
and had never run against. Thirty complete cycles matching that estate's known
backup activity settle the correlation arithmetic; these are what the run found
wrong.

**An unmatched creation now says whether the backup is still running.** The
reporter saw 32 creations, 31 removals, `incomplete_cycles: 1` — and that
creation was one minute old with the job confirmed running in Veeam. The number
was right and read as a failure. Each open cycle now carries `status: "open"`,
`age_hours`, `longest_completed_cycle_hours` and `possibly_in_progress`, and the
CLI stops printing the count as a warning.

The threshold is the VM's own history rather than a number chosen here: that
estate averaged 3.10 h and peaked at 8.88 h, another's will differ, and a fixed
cut-off would be this package guessing on every operator's behalf. With no
completed cycle to compare against, `possibly_in_progress` is `null` — unknown,
said as unknown.

**`list_virtual_machines` gained `name_filter`.** Told to "find the VM with
list_virtual_machines", their model reached for `folder_filter` and passed it a
VM name, because that was the only filter there and an estate of thousands has
no other way to search. The remedy this package's own error text prescribed
could not be carried out. The error now names the parameter and says it is a
substring, not the glob the old `abc*` wording implied.

**A quiet VM no longer looks like a truncated history.** When `task.maxAge >=
days` — 31 against their 30 — nothing inside the window can have expired, so a
recent oldest-task is the VM's first activity. That is now reported as
`window_fully_covered: true`, and `coverage_note` keeps its meaning of "part of
the window is missing": the CLI prints it as a warning, so saying "you are fine"
through it would have traded a false gap for a false alarm.

Also: `vpxd.task.maxAge` was still standing in the MCP tool description and the
CLI reference. That name raises `vim.fault.InvalidName`; it had been corrected
in the code and in the issue thread, and left in both documents.

## v1.10.0 — a cluster that was never recognised, and 1887 event descriptions that were

**`_is_cluster` never matched.** It compared `type(ref).__name__` against
`"ClusterComputeResource"` while pyVmomi reports the fully-qualified
`"vim.ClusterComputeResource"`. It never raised — it simply never matched, so
every investigation bundle returned `cluster: null` and dropped every
cluster-scoped alarm: 9 of 11 on the host this was caught with. Verified fixed on
a live 9.1 estate, and the qualified name reproduces on 8.0.3, so this was never
a 9.x behaviour. AIops re-exports these bundles, so the fix reaches it too —
hence the raised `vmware-monitor` floor there.

**Event catalogue: 443 usable keys out of 2328 descriptions, now 2328.**
`EventDetail.key` is a single class for all extended events, so 1887 distinct
descriptions collapsed onto two buckets and 81% of what vCenter publishes about
itself was discarded. Their real id sits ahead of a `|` in `fullFormat` — the
same value `Event.eventTypeId` carries. The two populations do not overlap: 0 of
441 classic entries contain a pipe, all 1887 extended ones do, the extracted ids
are distinct and none contains a space. On 9.1: ambiguous keys 2 → 0,
`esx.problem.*` in the catalogue 0 → 372, events ranked by name-prefix guess 38 → 0.

**Investigation bundles crashed on a standalone ESXi.** It exposes an event
manager and then refuses `QueryEvents` with `vmodl.fault.NotImplemented`; the
tolerated-fault list held only `NotSupported`. Its comment reasoned correctly
about which class *exists* and never checked which one ESXi throws. Both bundles
died there — on 4 of the 5 targets configured on the machine that found it —
after every other read had already succeeded. They now return everything else and
report `timeline_unavailable`, including when only *some* scopes were unreadable.

**vLCM counted hosts it could not scan as hosts needing patches.** Compliance was
`sum(1 for s in statuses if s.upper() not in ("", "COMPLIANT"))`, so UNAVAILABLE
and INCOMPATIBLE became findings by default. On a live cluster vCenter said
`non_compliant_hosts: []` — zero — and the tool reported four. The four
authoritative arrays are read directly now, and `unavailable_hosts`,
`incompatible_hosts` and `unknown_status_hosts` are their own numbers. The
function this replaces guarded the *opposite* error in its own docstring.

**A 404 whose answer was in the response body.** vCenter says "The last
remediation results for entity mgmt-cl01 are unavailable" — the cluster was never
remediated — and the tool discarded that to suggest the cluster id might be
wrong. Its sentence is used now, with the MoID pointer kept alongside on
cluster-scoped paths rather than replaced.

Also: `.env` permissions go through `vmware_policy.fsperms` instead of POSIX mode
bits, so this no longer prints an inert `chmod 600` on a platform with no mode
bits while `doctor` prints the opposite about the same file. Three
"pending live 9.1 verification" notes are retired — that replay has happened.

## v1.9.2 — the retention setting the coverage note named does not exist

First live run of the backup-window tool from issue #26, against vCenter 8.0.3.
The feature works end to end -- the teaching error for an unknown VM, the bounds
check, and the coverage note that separates "no backups ran" from "vCenter has
no record of this VM at all" all behaved as designed.

One thing did not. When task history had aged out, the note told the operator the
setting responsible was `vpxd.task.maxAge`. That name answers
`vim.fault.InvalidName` on vCenter 8.0.3 -- `vpxd.task` is what the documentation
calls the owning service, and the option is `task.maxAge`. An operator following
the hint got an error instead of a number.

The note now reads the real value rather than quoting the documented default at
someone whose retention was changed: `vCenter keeps 30 days of task history --
task.maxAge`. It falls back to naming the setting alone when the read fails,
because a wrong number is worse than no number.

Verified on live hardware: `task.maxAge = 30`, `task.maxAgeEnabled = True`;
`QueryOptions("vpxd.task.maxAge")` raises.

The read-only gate flagged the new `QueryOptions` call and it was allowlisted
with a stated reason, as designed.

## v1.9.1 — 41 of 50 real events ranked "unknown" — the catalogue was collapsing 2328 descriptions into 443


**Event severity: the catalogue was silently misclassifying, not merely missing.**
On a real VCF 9.1 estate 41 of 50 events came back `severity="unknown"`, every one
an `esx.problem.*` -- including `esx.problem.visorfs.ramdisk.full` ("The ramdisk
'vsantraceFailover' is full."), 41 times on one host.

vCenter published 2328 event descriptions and the catalogue built from them held
443 keys. pyVmomi's VMODL declares `EventDescription.EventDetail.key` as a *type*,
and the thousands of distinct `esx.problem.*` types all arrive as the one class
`vim.event.EventEx`, so writing them into one dict key meant the last description
parsed won and every event under that key inherited its category. That is a
confident wrong rank, which is worse than no rank.

A key whose descriptions disagree is now discarded rather than overwritten, and
every row carries `severity_source` -- `override`, `event`, `catalogue`,
`name_prefix` or `unclassified`. A caller that cannot tell "vCenter called this
info" from "nothing could rank it" cannot tell a quiet estate from a blind one.
An `esx.problem.*` type nothing else ranks is reported as `warning` from the
naming convention, with the source saying so. When descriptions had to be
discarded the envelope carries `catalogue_coverage` naming how many.

**The suite now runs on a cp936 machine.** Round 3 of the VCF 9 field testing ran
on Windows Server 2025 with locale cp936. Across the family four repos' suites --
1687 tests -- never executed at all, dying at collection reading our own UTF-8
sources, and 101 more failed the same way. Most of those were the tests that
verify the destructive-operation guardrails: the guardrails were fine, the tests
that check them could not open a file. On the UTF-8 CI every one of them was
green. A security test that cannot run is not a security test.

Every text read and write here names its encoding now, `tests/` included -- the
previous round fixed only the package, which is why this came back. A gate in
`family_smoke` scans both trees by AST, and the whole family's suites were re-run
under an ASCII locale to confirm: 15 of 15 green, from 1 of 15.

**`--help` no longer dies on a console that cannot encode it.** On any console
whose encoding cannot carry the characters in our own help text, `--help` exited
with a `UnicodeEncodeError` traceback -- unavailable exactly on the machines
where it is most needed. Four repos were affected; the handler is now relaxed in
all fifteen so a glyph degrades instead of killing the command.

**Its environment resolver no longer answers for other skills.**
`set_environment_resolver` wrote one process-global slot and twelve servers
registered into it at import time, so the last one won for all of them --
measured taking a `freeze-production-writes` rule from DENY to ALLOW on another
skill's production target. Registration is keyed by skill now (requires
vmware-policy 1.12.0).

**The `.env` permission check stopped being permanently red on Windows.** It was
POSIX-only, and `chmod 600` there exits 0 without changing any bits -- so
`doctor` printed a failure on every run with a remedy that could not clear it.
Three states now, via `vmware_policy.fsperms`: only a demonstrated exposure
fails, and "this platform cannot answer" says so and offers `icacls`.

**Unknown tool arguments are refused instead of dropped.** The schema declared
`additionalProperties: false` and the runtime accepted them anyway, so a filter
argument whose name a model guessed wrong returned the *unfiltered* result with
nothing to indicate anything had been discarded. Fixed in vmware-policy 1.12.0
and in force here.

Requires vmware-policy 1.12.0.

## v1.9.0 — backup windows from snapshot task history (issue #26)

New read-only tool `vm_backup_snapshot_history` (31 → 32 tools), requested by
@juanpf-ha. Image-level backup products snapshot a VM, copy the frozen disks,
then delete the snapshot; vCenter records both ends as tasks, so the period a
backup held the snapshot open is recoverable without credentials for the backup
server. Four hour statistics — backup active, snapshot present, total window,
removal itself — plus the cycles that never got a matching removal.

It is a **lower bound on the job, not its duration**: work the product does
before the snapshot is taken and after it is removed is invisible to vCenter.
The qualifier ships in the payload's `basis` field rather than only in the docs,
so a caller quoting the figure cannot lose it.

Two ways this tool could have reported calm when it should not, both closed:

* `history_unavailable` is set when the task history could not be read at all
  (no permission, no task manager). Zero cycles then means "could not look",
  not "no backups ran", and the two must not arrive looking identical.
* `coverage_note` is set when vCenter has already expired part of the requested
  window. Task history ages out on `vpxd.task.maxAge` — 30 days by default — so
  a 90-day request can silently describe 30 days. It now says so.

Duplicate VM names raise `AmbiguousVMError` instead of resolving to the first
match: a duration attributed to the wrong same-named VM is indistinguishable
from a correct answer once it leaves the tool.

The issue proposed matching `TaskInfo.Name`, and pyVmomi declares that field as
a **ManagedMethod, not a string** — the same shape that made v1.8.14 flood. The
wire name is read off `name.info.wsdlName`, alongside `descriptionId` and
`description.key`; the localised `description.message` is never matched on. A
test pins all three shapes against the SDK.

Also: `get_events`'s `severity` is now `Literal["critical", "warning", "info"]`,
so the values reach the MCP schema. Previously an unrecognised severity was
ranked by `SEVERITY_ORDER.get(sev, 1)` — a typo filtered at warning level and
returned a plausible, wrong list without raising. A new gate pins the schema's
enum against the implementation's own set.

The four vSphere calls the collector needs (`CreateCollectorForTasks`,
`RewindCollector`, `ReadNextTasks`, `DestroyCollector`) are recorded in the
read-only allowlist with stated reasons and receiver pins.

## v1.8.15 — the event catalogue key is a type, and v1.8.14 flooded because of it

v1.8.14 replaced 23 hardcoded event-class names with vCenter's own published
catalogue. The reasoning held; the type did not. pyVmomi's VMODL declares
`EventDescription.EventDetail.key` as a **type**, not a string, so on a live
vCenter `str(key)` renders "<class 'pyVmomi...VmPoweredOnEvent'>" and matches no
event's class name. Every event fell through to "unknown" — which ranks with
warning so that an unrankable event is not hidden — and a fix meant to stop
*hiding* events flooded instead: 1000 of 1000 unclassified, 998 rows returned,
89% of them login noise. It shipped because the tests mocked that key as a
string, validating where the defect could not appear.

The read-only claim is also now enforced by something that can enforce it. The
old check was 33 string literals shell-grepped at the source; injecting 18 real
destructive pyVmomi calls left it green. It is an AST gate now, with the
allowlist checked against pyVmomi's own type metadata (195 managed types, 1386
methods) and a deny half derived from vSphere's RBAC privilege data. Same
experiment re-run: the old check killed 13 of 29 injections, the new one kills
27, and the two survivors are declared blind spots pinned as tests asserting
they are still blind.

**The `vmware-policy` floor moves to >=1.11.0.** Policy 1.11.0 stops the engine
failing open: on a host whose locale is not UTF-8, reading `rules.yaml` raised a
decode error that was swallowed, and a `freeze-production-writes` rule came back
ALLOW. No new API is used here, so the floor could have stayed — it is raised
because leaving it low means a user resolving 1.10.0 keeps the permissive engine
and the fix never reaches them. One behaviour travels with it: on a host whose
rules file cannot be read, operations move from all-allowed to all-denied.
`VMWARE_POLICY_DISABLED=1` is checked above the rules, so the escape hatch does
not itself depend on them loading.

Also in this release: the suite no longer appends to the operator's real
`~/.vmware/audit.db`. It held over 30,000 rows dominated by tool names nobody
had invoked, including 1,400 entries for a destructive operation that never
happened — an audit trail carrying test fiction cannot answer the question it is
kept for.

## v1.8.14 — the schema an agent reads now carries the descriptions

Parameter descriptions reach the JSON schema for the first time. An MCP client
sees the schema, not the docstring, and this repo's coverage of `description`
and `additionalProperties` was 0% — while nearly every parameter was already
described in an `Args:` block no client ever receives.

Measured on a real VCF 9.1 estate, the gap produced a silent failure with no
error at any stage: a parameter name guessed wrong is discarded and the tool
returns the full unfiltered result; a value guessed wrong (`power_state=
"running"`) returns 0 rows where there were 11.

vmware-policy 1.10.0's `describe_tool_parameters` copies what is already
written, so the docstring is now load-bearing and the two cannot drift apart. It
removes the `Args:` block from the description once copied — both travel in
every `tools/list` response, so leaving it bills the same sentences twice
against the manifest's token budget. `additionalProperties` is closed: an open
schema is room for a model to invent arguments that are then silently
discarded, which is the other half of the same failure.

**The `vmware-policy` floor moves to >=1.10.0.** Older releases have no
`describe_tool_parameters`, and resolving one gives an ImportError at server
start rather than a missing feature.

Also in this release: the read-only claim is now enforced by something that can
enforce it. `test_no_destructive_code.py` was 33 string literals shell-grepped
against the source, under a docstring calling itself "the most critical test".
Injecting 18 real destructive pyVmomi calls left it green — `PowerOnVM_Task(`
was not in the list at all, and the one pattern that did fire is bypassed by a
space before the parenthesis.

It is now an AST gate: every vSphere method the package calls must be on a
reviewed allowlist, with the set of what vSphere offers read out of pyVmomi own
type metadata (195 managed types, 1386 methods) rather than hand-written. Two
second nets are derived from vSphere own RBAC data — an allowlisted method that
returns `vim.Task`, or that vCenter gates outside System.Read/View, needs an
explicit reasoned exemption. The whole package calls nine methods; two are
exempted and argued in place.

Re-running the same experiment: the old check killed 13 of 29 injections, the
new one kills 27. The two survivors are pre-declared blind spots — a method name
composed across two statements, and eval dispatch — pinned as tests asserting
they are *still* blind, so the day one becomes catchable the suite fails rather
than the docstring going quietly stale.

The documentation was corrected to match. "Cannot modify, create, or delete any
resource" became "has no code path that does": there is no runtime interceptor,
and every place claiming enforcement now names the mechanism, states the two
limits, and points at a read-only vCenter account as the backstop that does not
depend on this repo. The Chinese README also said 27 tools where there are 31.

## v1.8.13 — five things that answered when they should have said "I don't know"

Found by running the family against a real VCF 9.1 estate, where four of eight
ESXi hosts were `notResponding`. Every defect here passed the existing suite.

**`infra ntp` reported unreachable hosts as misconfigured.** vCenter has no
`config.dateTimeInfo` for a host it cannot reach, and the HostServiceSystem is
unreadable, so the defaults — no servers, service not running — supplied the
verdict: byte for byte the row a genuinely misconfigured host produces. An
operator would have gone and configured NTP on four machines that may already
have it. Unreachable hosts now report `reachable: false` with null facts and the
`connectionState` in the note, and the envelope carries `hosts_unreachable`,
because a caller filtering for `healthy is False` otherwise learns nothing about
an estate half of which went unasked. The same defect one level down is fixed
with it: a *connected* host whose config could not be read was also reported
misconfigured.

**`health events` printed a green "No events above warning" over five real
warnings.** Severity came from three hardcoded sets of pyVmomi class names — 23
of them, against vSphere's thousand-odd event types — ending in `else: "info"`,
which the default filter then dropped. It now asks vCenter's own published event
catalogue, and identifies `EventEx` by its `eventTypeId`: every one of those
shares the class name "EventEx", so they could never have matched by name even
in principle. What neither can rank is returned as `unknown` and counted, not
demoted to `info` and hidden.

**`doctor` cleared an estate it had not checked.** It authenticated
`default_target` and stopped, so five targets with three wrong passwords came
back "All checks passed" — and the failure that followed told the user to run
the doctor that had just cleared them. Every target is now attempted, and one
bad credential no longer hides the state of the others.

**The CLI, the doctor and the MCP server opened different config files.** With
`VMWARE_MONITOR_CONFIG` set, the server read that file while `load_config()`
read the default — the agent and the human on different vCenters, with the
doctor reporting on the human's. The precedence now lives in one
`resolve_config_path`, and a structural test keeps the callers from drifting
apart again.

**`server.json` never started the MCP server.** It carried only the package
identifier, so a registry client composed `uvx vmware-monitor`, which runs the
CLI and exits. It now declares the `mcp` subcommand and the config variable.

## v1.8.12 — three defects a mock could not have shown

Every one of these was found by pointing the tool at a real ESXi host and a real
vCenter, and every one had passed the full suite.

- **A standalone ESXi reported 0 VMs, 0% usage, and "no issues detected".** The
  host was at 70.7% memory with three VMs running. The VM pass had no fallback
  to the standalone bucket, so every VM outside a cluster was silently skipped;
  and capacity totals were only ever read from cluster properties, so the
  standalone bucket divided by zero and reported 0.0% — indistinguishable from
  an idle host. Any ESXi without vCenter — normal for labs, edge sites and small
  installs — got an all-clear regardless of its actual state. All five existing
  tests built a cluster, so the path could not fail in any of them.
- **Two of three critical alarms were invisible to the health summary.** A live
  vCenter held an expired licence, an expired root password, and a host TPM
  alarm. `get_active_alarms` returned all three; `cluster_health_summary`
  counted one, because it scanned clusters and hosts and nothing above them.
  Alarms raised on the root folder belonged to no bucket. Had the two
  vCenter-level ones been the only alarms present, "is anything on fire?" would
  have answered no. Measured before fixing: alarms propagate upward, so reading
  a parent's list wholesale double-counts — the first attempt did exactly that.
- **The SSL config key in every doc was one the code has never read.**
  SKILL.md, README, README-CN, SECURITY.md, capabilities and setup-guide all
  said to set `disableSslCertValidation: true`; `config.py` reads `verify_ssl`.
  Following our own instruction produced a config the code ignores and a failure
  naming a key the docs never mention.

Two error messages also stopped being unhelpful. `vmodl.fault.NotImplemented` —
what a standalone ESXi answers for vCenter-only services such as the event query
— was met with "run doctor to verify connectivity and credentials", and doctor
passes. And a vCenter still booting made pyVim raise a bare `Exception` that no
clause caught, so twenty lines of library internals reached the terminal.

## v1.8.11 — two wrong numbers: the server's own version, and the advertised tool count

Both defects were invisible to the test suites and both were user-facing.

- **The MCP server reported the SDK's version as its own.** `FastMCP` accepts no
  `version` argument and leaves the lowlevel server's at `None`; with it `None`
  the SDK answers `initialize` with its OWN version. Every skill in the family
  therefore told its client it was mcp 1.29.1 — a number that exists for no
  package here, and one that would change with an SDK bump and no code change of
  ours. Verified end to end rather than by reading: unset the field and a probe
  server reports the installed SDK's version; set it and it reports ours.
- **server.json advertised a stale tool count.** That number is what MCP Registry
  publishes and what the plugin manifest and marketplace copy, so one stale
  integer was wrong in three public places. Corrected against the registered
  tools: 27 advertised, 31 real. README and SKILL.md were already right.

Also new: this repo is installable as a Claude Code plugin
(`/plugin install vmware-monitor@vmware-skills`). The skill and its MCP server arrive in
one step; nothing is duplicated, the manifest points at the existing `skills/`
tree. family_smoke gained three gates — the server's reported version, the plugin
manifest's agreement with pyproject, and the advertised tool count against the
live registration.

## v1.8.10 — vSphere 9.1 read surface: memory tiering + vLCM patch compliance + deployment size (27 → 31 tools)

Four new **read-only** tools for vSphere / VCF 9.1. This skill stays code-level
non-destructive: every one of these only *reports* — none can enable a tier, run a
remediation, or resize the appliance.

### Added — 4 vSphere 9.1 read tools (27 → 31, all read-only)

- **`host_memory_tiering`** — per-host memory tiering (DRAM/NVMe tiers) and the
  derived NVMe *uplift ratio* (total tiered bytes ÷ DRAM), so an operator can see
  how much of a host's apparent RAM actually rides on NVMe. Reads pyVmomi
  `HostSystem.hardware.memoryTieringType` / `hardware.memoryTierInfo` in a single
  PropertyCollector batch (no per-host round-trip — issue #31 class). Requires
  ESXi/vCenter **8.0U3+**; a host with tiering off reads back as `tiering_type`
  "noTiering", `nvme_gb` 0.0 — a real "checked, none", not a gap. Returns the
  family list envelope.
- **`cluster_patch_compliance`** — vLCM software (patch) compliance for one cluster
  over the vSphere Automation REST API. Takes the cluster **MoID** (e.g.
  `domain-c123`), not the display name.
- **`cluster_last_apply_result`** — result (status + end time) of the last vLCM
  remediation on one cluster (REST). Reports the outcome only; never runs an apply.
- **`vcenter_deployment_size`** — vCenter appliance deployment size class (REST,
  **new in 9.1**).

The three REST tools authenticate with the **same per-target credentials** as the
SOAP path and only ever GET. HTTP errors are translated **centrally** in the new
`rest.py` (踩坑 #37): 4xx → an authored, leak-free teaching error (a 404 names how
to get the right cluster MoID); 5xx / timeout → a "not ready" signal the tool turns
into `{"available": false, …}` instead of crashing — because vSphere 9.1 exposes
**no** patch-in-progress status endpoint, a 503 *is* the mid-patch signal, tolerated
as a state rather than raised as a fault.

CLI parity: `memory tiering`, `patch compliance <moid>`, `patch last-apply <moid>`,
`deployment-size` (see `references/cli-reference.md`).

### Honest beta caveats — endpoints verified, field names not yet replayed live

**Read this before trusting a field value.** The verification done today is at the
**path/endpoint level only**, not against a live 9.1 appliance:

- The three REST **paths** are verified in the family VCF 9.1 endpoint spec (§D,
  cross-checked against the Broadcom vcf-api-specs 9.1.0.0 OpenAPI) and pinned by a
  regression test that rejects any off-spec or hallucinated path. The pyVmomi
  memory-tiering **property chains** are verified against the installed pyVmomi 9.x
  type metadata.
- But the **JSON field names** those REST endpoints return have **not** been
  replayed against a live 9.1 vCenter from this skill. Every field is therefore read
  **defensively** (`.get` / `getattr`, absent → omitted, never a crash), and each
  REST result **self-labels** via its `note`:
  `"endpoint verified (spec §D); field parse best-effort pending live 9.1 vCenter"`.
  Where the schema spelling is genuinely uncertain — the per-host compliance status
  key — both plausible names (`compliance_status` / `status`) are tried, and if
  *neither* is present `non_compliant_hosts` comes back **`null` (unknown), never a
  false `0`**.
- The session-bootstrap `POST /api/session` is the long-standing documented
  vSphere Automation Basic-auth → session-id exchange (not a §D *data* path, listed
  separately in the spec so the guard allows it explicitly rather than by accident).
- No `X-VC-Maintenance*` header family and no `…/maintenance` patch-status path are
  used — the spec documents them as non-existent, and a test forbids reintroducing
  either as a path substring.

There is no PromQL / PAIS / collector-pending surface in this skill; the only
"inferred" thing here is the REST field parse described above, and it is labelled in
every result rather than hidden.

### Fixed — Fable5 review (three code fixes + a doc guard)

- **`_target_config` (CLI) resolves config WITHOUT opening a SOAP session** — the
  REST commands are meant to tolerate a mid-patch vCenter (503) and degrade to
  `{available: false}`. The pre-fix path did a pyVmomi `SmartConnect` just to
  resolve the target, so the SOAP login would fail on that same 503 and kill the
  command *before* the degradation could run. Config is now read directly (the same
  thing the MCP path does), no `ServiceInstance` opened.
- **`patch compliance` returns `non_compliant_hosts=None` (unknown), never a false
  `0`, when the host-status schema key is unmatched** (踩坑 形态 #1: an unmatched
  read is "unknown", not "none" — a compliance tool must not silently claim
  all-compliant because it looked for the wrong field).
- **`host_memory_tiering` on a pre-8.0U3 target raises a teaching `ValueError`
  naming the version**, instead of leaking an opaque `vmodl.query.InvalidProperty`.
  (The handler catches the real class `vmodl.query.InvalidProperty`, *not* a
  non-existent `vmodl.fault.*` — that lookup would itself crash, 踩坑 #40.)
- **Doc guard** — a regression test now asserts SKILL.md's advertised MCP tool count
  and the four new tool names track the live `mcp.list_tools()` registry (踩坑 #34).
  Verified this release: live count **31**, SKILL.md header and full tools table both
  read 31 with no phantom entries.

Housekeeping: MCP-server modules are pinned against pyupgrade's `UP007`/`UP045`
so the reflected tool signatures stay `Optional[X]` and never become PEP 604
`X | None` (踩坑 #33); an unused `VmomiJSONEncoder` import was dropped.

## v1.8.9 — moved to vmware-skills org + MCP Registry namespace io.github.vmware-skills/vmware-monitor

Repo transferred from github.com/zw008 to github.com/vmware-skills (redirects preserve old links).
MCP Registry server renamed to `io.github.vmware-skills/*`; the old `io.github.zw008/*` entry is deprecated.
All in-repo links updated. No functional code change on this line beyond the org move.

## v1.8.8 — test suite validated against the shipped Policy; docstring correction

Two developer-facing fixes:
- the `environment` config-field docstring now describes it accurately (an optional
  label a `deny` rule may scope to; the "warn now / refuse next major" gate was
  removed in 1.8.7)
- the regression suite now runs against vmware-policy 1.8.x's current shape (a stale
  test asserting the removed declared-environment enforcement is retired)

No runtime behavior change; this read-only skill is unaffected by the family's CLI
`@guarded` rollout.

## v1.8.7 (2026-07-21) — the skill-level read-only switch is removed; read/write authorization is the vCenter account's job (RBAC)

### Removed: `VMWARE_READ_ONLY` / `read_only:` — give the agent a read-only service account instead

The skill-level read-only switch is gone. It was enforced only on the MCP tool
registry, and any agent with a shell (every SKILL.md grants `allowed-tools: Bash`)
could reach the same change one CLI command away — so it withheld the *tool*, not
the *capability*. It was never a real boundary.

To run an agent read-only, give it a **read-only vCenter/NSX service account
(RBAC)**. Writes are then refused at the platform, un-bypassably, regardless of
surface or shell — the one place read/write control cannot be stepped around. A
config still carrying `read_only: true` is ignored, with a one-time warning that
names the replacement (no silent behavior change).

### Removed: approval tiers and the declared-environment gate (via vmware-policy)

The graduated-autonomy approval tiers (`confirm`/`dual`/`review`) and the "declare
an environment or be refused" baseline are removed — they only ever fired on the
rarest configuration while carrying the family's most complex machinery. Opt-in
`deny` rules and the maintenance window remain, and apply identically wherever a
tool runs.

### Added: offline / air-gapped install docs

The README now covers installing from source without editable mode (for older
`pip`) and building wheels to carry onto an air-gapped host — the modern PEP 517
layout has no `setup.py` by design, which is expected, not a missing file.

This release also carries the accumulated fixes staged since 1.8.5.

## v1.8.6 (unreleased) — `vms` comes back as a deprecated alias

### Fixed — a v1.8.0 rename that broke callers without telling them

v1.8.0 said every `[READ]` list tool now returns the family envelope "instead of
a bare array". For `list_virtual_machines` that was not true: it had returned a
keyed dict, `{total, mode, vms, hint}`, and the conversion renamed `vms` to
`items`.

The distinction matters because it decides whether you find out. Replacing a
bare array with a dict breaks loudly — `result[0]` raises. Renaming a key inside
a dict that was already there breaks quietly: `result.get("vms", [])` kept
returning a value, just always `[]`. **In a monitoring tool an empty VM list
does not read as an error. It reads as "there are no VMs."**

The v1.8.0 notes made this worse rather than surfacing it. A reader who used
`list_virtual_machines`, checked the sentence, saw that their payload was a
keyed dict and not a bare array, would correctly conclude the described change
was not theirs — and ship the bug. The v1.8.0 entry below now carries a
correction saying so explicitly.

**`vms` is restored as a deprecated alias**, pointing at the *same list object*
as `items` rather than a copy, so the two cannot drift. `items` remains the
primary key and the documented one. **`vms` is removed in 2.0** — migrate.

Pinned by `tests/eval/regression/test_deprecated_key_aliases.py`, which asserts
a pre-v1.8.0 caller still sees its VMs, that the alias is the same object
(verified by mutating one and reading the other), and that it survives both
truncation and auto-compact — auto-compact rebuilds the row list, so an alias
captured too early would point at the discarded full-field rows.

Three sibling skills shipped the same shape and are fixed in the same release:
`list_tkc_clusters` and `list_namespace_storage_usage` in vmware-vks, and
`list_vm_tags` in vmware-nsx-security.

---

## v1.8.5 (2026-07-20) — the two fixes v1.8.4 announced now actually work

Four adversarial reviews of v1.8.4 found that both of its headline fixes were
incomplete in ways the release notes did not reflect. This release makes them
real. If you are on 1.8.4, this is the one to take.

### Fixed — a failure that was *returned* was still audited as a success

vmware-policy 1.8.4 added `report_tool_failure()` for tools that catch an
exception and return an error payload instead of raising. **No skill called it.**

Every string-returning tool therefore kept doing exactly what 1.8.4 said it had
stopped doing: writing `status=ok` to `~/.vmware/audit.db` for an operation that
failed, recording an undo token for a change that never happened, and telling the
circuit breaker the call succeeded so repeated failures never tripped it.

The surface this covered is not marginal:

| Skill | What was mis-audited |
|---|---|
| vmware-aiops | 25 of 49 tools, including **every undo-bearing write** — a failed `vm_power_on` left an undo token saying "power it back off" |
| vmware-avi | all 28 tools, including `vs_toggle` and `ako_restart` |
| vmware-storage | all 4 write tools |
| vmware-nsx | the 5 delete tools |

vmware-avi is worth calling out: before 1.8.4 its exceptions propagated and the
audit was correct. 1.8.4 caught them and returned a string, so **that release made
its audit trail worse than it had been.**

Skills whose tools already return dict payloads (vmware-monitor, vmware-vks,
vmware-aria, vmware-log-insight, vmware-harden, vmware-debug, vmware-pilot) were
already detected correctly. They gained a test proving it rather than a redundant
call.

### Fixed — narrowing `OSError` did not close the leak it was meant to close

1.8.4 narrowed the `_safe_error` passthrough because bare `OSError` let TLS and
DNS failures reach the agent with hostnames and certificate subjects in them.
That narrowing had no effect on the error it was written for:

```
ssl.SSLCertVerificationError → ssl.SSLError → OSError, ValueError
```

`ValueError` has been on every allowlist since long before 1.8.4, so a
certificate failure kept passing through — the commonest self-signed-certificate
failure in this family, carrying the hostname it was checked against. An
allowlist structurally cannot express "not this one".

Where `ssl.SSLError` can actually surface — the pyVmomi skills — it is now
reduced *ahead* of the allowlist. In the httpx skills TLS arrives wrapped as
`httpx.ConnectError`, and in vmware-avi as `requests.exceptions.SSLError`, so the
guard cannot fire there; in those skills the leak was the raw exception
interpolated into an already-allowlisted `*ApiError`, and that is now authored
text naming the config target and `verify_ssl` instead of the exception.

The missing-password error — this family's most common first-run failure, whose
entire remedy is the environment variable name it carries — keeps its message
through a narrow `ConfigError(OSError)` rather than the base class. Connection
failures are translated at the connection layer into an authored remedy that
names the target and the setting to change, with the raw detail left on
`__cause__` for the server log.

### Also fixed

- **vmware-vks**: the quickstart documented a password variable the code never
  reads — following `README.md` verbatim produced "Password not found". Five
  places, plus six references to a `doctor` command this CLI has never had, two
  descriptions promising fields the tools do not return, and eight teaching
  messages that `RuntimeError` was masking.
- **vmware-nsx**: an error cited `--route-advertisement`; the flag is `--advertise`.
- **vmware-pilot**: `get_workflow_status` told the model to call `approve` — a
  tool the read-only gate withholds — as the required next step; and a hint
  pointed at a filename that could never appear in that message.
- **vmware-aiops**: `vm_task_status` polling a *failed task* returned
  `{"state": "error", "error": ...}` from a successful read, which the new
  detection read as the call itself failing. The field is now `task_error`.
  **This is a breaking change for anything parsing that payload.**
- Several remedies that were still being cut by the 300-character cap the 1.8.4
  notes claimed to have addressed.

### Known and not fixed

`ConnectionError` remains one type from two sources in several skills — a
skill's own authored message and urllib3's `HTTPSConnectionPool(host=..., port=...)`
share it, and an allowlist cannot separate them. vmware-vks is converted; the
rest need their own domain type and are deferred rather than half-done.

## v1.8.4 (2026-07-20) — errors that teach, and tool descriptions a small model can route from

A capability eval was rolled out across the family and asked two open questions:
when a call fails, is the model told enough to fix it, and can it pick the right
tool from the description alone? Both answers were worse than anyone thought, and
in several places the reason was that the measurement was looking somewhere other
than where the model reads.

### Fixed — teaching messages were being discarded on the way to the agent

`_safe_error` reduces unrecognised exceptions to `"<Class>: operation failed."`
so raw API text, credentials in URLs and internal paths cannot reach an agent.
Its allowlist held only the builtin validation errors — so this skill's **own**
domain exceptions, the ones that exist precisely to carry a corrected next step,
had their messages replaced by their class names.

The effect was invisible from the CLI, which prints those messages in full.

The worst case was shared by nine skills: `config.py` raises exactly one
`OSError`, the missing-password error, whose entire remedy is the environment
variable name it names. An agent hitting an unconfigured target received
`OSError: operation failed.` and had nothing to act on. That is the family's most
common first-run failure, and it landed one release after the documented variable
names were corrected — so the message that would have unstuck the operator was
the one being thrown away.

The rule is now the property it always meant: **every exception this skill raises
on purpose passes through**, and only genuinely unplanned ones are reduced.
`RuntimeError` stays reduced — it is the generic catch-all and in several skills
carries raw upstream text.

### Fixed — error messages now carry the correction

Every message that reported a failure without saying how to recover was
rewritten: it names the offending value, gives an imperative remedy, and names
something concrete to act on — a tool that exists, a real CLI command, a config
file, an environment variable. Recovery becomes an instruction-following problem
rather than an inference one, which is what a weak model can still do.

Three classes of defect surfaced while doing it:

- **Remedies that were never delivered.** `_safe_error` truncates with no
  ellipsis, so a message longer than the cap loses its closing sentence
  silently. One message had been shipping at 396 characters against a 300-char
  cap — its remedy had never once reached an agent. Messages now lead with the
  remedy so a long interpolated value truncates the expendable detail instead.
- **Commands that do not exist.** One skill's error hints named a `doctor`
  subcommand it does not have.
- **Tools that do not exist.** A tool description pointed at two sibling-skill
  tools that had been renamed, and another named a tool that had moved to a
  different skill entirely.

### Improved — tool descriptions state when to use them and what to call next

The description is the API for a small model: an unstated routing rule is a
routing rule that does not exist, and a tool with no stated next hop is one the
model stops at. Descriptions now say when to prefer this tool over a sibling,
what shape comes back, the caveat that bites, and which tool to call after.

**Manifest size did not grow.** Descriptions load into every session, so the
routing clauses were paid for by cutting duplicated reference material —
repeated boilerplate, examples that restated the parameter list, and prose
copies of the pagination contract.

### Note

Every tool and CLI command named anywhere in this release was verified against
the live MCP registry and the live command tree, not against documentation.

## v1.8.3 (2026-07-20) — credentials resolve as a pair; documented env vars now exist

### Added — the per-target username can come from the environment

Adapted from [VMware-AIops#33](https://github.com/vmware-skills/VMware-AIops/pull/33) by
@wright-bench, with thanks. The password already resolved from an env var; the
username did not, so a deployment injecting credentials from a secret store
(systemd `EnvironmentFile`, container secrets, a vault sidecar) could externalise
only half of the pair — and a config-file username paired with an env password
from a different account logs in as nobody.

`<PASSWORD-KEY-PREFIX>_USERNAME` now overrides the `username:` in config.yaml,
using that skill's own password-key convention. Absent, config.yaml still wins;
nothing changes for anyone not setting it.

**Resolved on every access, like the password.** The contributed version read the
username once at load time while the password stayed a property, which
reintroduces exactly the split the override exists to prevent: a sidecar rotating
both halves mid-process moves the password and leaves the username behind. A test
pins that both halves resolve at the same moment.

### Fixed — documented credential variables that the code never read

Rolling the above across the family surfaced a separate defect: four skills
documented a password variable their own loader does not look up. An operator
following the documentation exactly — correct file, correct place, correct-looking
name — got "Password not found".

| Skill | Documented | Actually read |
|---|---|---|
| vmware-nsx | `VMWARE_NSX_<TARGET>_PASSWORD` for target `nsx-prod` → `VMWARE_NSX_PROD_PASSWORD` | `VMWARE_NSX_NSX_PROD_PASSWORD` |
| vmware-nsx-security | `VMWARE_<TARGET>_PASSWORD` | `VMWARE_NSX_SECURITY_<TARGET>_PASSWORD` |
| vmware-aria | `VMWARE_<TARGET>_PASSWORD` | `VMWARE_ARIA_<TARGET>_PASSWORD` |
| vmware-vks | `VMWARE_<TARGET>_PASSWORD` | `VMWARE_VKS_<TARGET>_PASSWORD` |
| vmware-avi | three different forms across three files | `<CONTROLLER>_PASSWORD` |

The prefixes genuinely differ per skill, so nothing could be fixed by
standardising a pattern — each repo's docs were corrected against its own code.
The code was left alone: changing a key would break every existing deployment.

`family_smoke.sh` now compares the credential variables named in each repo's docs
against the ones that repo's code builds, so the two cannot drift apart again.

## v1.8.2 (2026-07-20) — the MCP server moves into the package namespace

### Fixed — co-installing two skills broke all but the last one

Every skill shipped its MCP server as a **top-level `mcp_server` package**. Python
has one top-level namespace, so installing any two of them into one environment let
the second overwrite the first — silently, with no error and no warning.

    uv tool install vmware-aiops   ->  49 tools   (correct)
    uv pip  install vmware-aiops   ->  27 tools   (Monitor's read-only server)

vmware-aiops depends on vmware-monitor, so this was not an edge case: **every pip
install hit it**, and the operator got 27 read-only tools where 49 were expected,
with all 35 write tools missing. Docker images, shared MCP hosts and CI runners that
install more than one skill were affected the same way.

The server now lives at `vmware_<skill>/mcp_server/`, a name only this package can
claim. Introduced 2026-02-26; it survived 70 releases because every test ran against
a single package in its own repo, where the local directory shadows site-packages —
the conflict was invisible by construction.

**Migration.** Console scripts are unchanged: `vmware-<skill>` and
`vmware-<skill>-mcp` work exactly as before, as does `"command": "vmware-<skill>",
"args": ["mcp"]` in an MCP client config. Only a direct `python -m mcp_server`
breaks; use `python -m vmware_<skill>.mcp_server`.

### Added — `references/agent-guardrails.md` in every skill

The operating rules for local and small models (Llama 3.3 70B, Qwen, Mistral via
Goose / Ollama / OpenShift AI) existed in two skills. They now ship in all 13, each
with its own tool counts and failure modes, and are linked from every SKILL.md.

### Fixed — error messages now name a tool that exists

`VM '...' not found. Run list_vms ...` named an internal ops function, not an MCP
tool. A model following that instruction called something that does not exist, on
the one path where it was already recovering from a failure. `family_smoke.sh` now
checks every tool name in every error message against the whole family's live
registry — the capability eval grades an error's *shape*, and shape does not imply
truth.

### Fixed — documentation that pointed at files which do not exist

93 install instructions across Monitor and AIops told operators to copy
`codex-skill/AGENTS.md`, `gemini-extension/GEMINI.md`, `trae-rules/project_rules.md`
or `kimi-skill/SKILL.md`. None of those directories exist in any repo, and CLAUDE.md
forbids recreating them — so every one of those commands failed. Where a platform
reads plain markdown (Codex, Kimi, Trae, Aider, Continue) they now point at the real
`skills/vmware-<skill>/SKILL.md`; Gemini CLI, which needs a manifest none of the
repos ship, was downgraded to the context-file and MCP paths that do work.

`/plugin marketplace add` was removed from both repos and from three setup guides:
the `plugins/` source directory it needs was deleted in March and is on CLAUDE.md's
forbidden list, so that path could not be made to work either.

### Removed — the stale `.agents/` copy

A 24-line subset of the maintained 305-line SKILL.md, missing `summary`,
`investigate`, `attention` and `cluster_health_summary`.

## v1.8.1 (2026-07-19) — read-only mode reaches the surfaces that teach it

v1.8.0 put read-only mode in the code and documented it in the README only.
Every other layer was empty, and each serves a different reader: SKILL.md is what
the agent loads, setup-guide is what an operator reads while configuring, `doctor`
is where they verify it took. The gap had two concrete costs.

An agent read SKILL.md, called a write tool the gate had withheld, and got nothing
back — with no way to learn that the absence was a deliberate lockdown rather than
a fault. It reads as a broken tool, so the model retries or hunts for a workaround.

An operator who set the switch had no way to confirm it. The only signal was a line
in the MCP server's start-up log.

### Added — the feature is now documented where each reader looks

- **SKILL.md** — a short section telling the agent that a missing write tool is a
  lockdown, not a fault: name the blocked operation, do not retry, do not route
  around it.
- **references/setup-guide.md** — the operator's view: how to enable it, the
  precedence chain, and how to verify.
- **references/capabilities.md** — which tools the gate withholds.

### Added — `doctor` reports the read-only state

`vmware-monitor doctor` now shows whether read-only mode is on, **which** of the three
switches decided it, and the value as written. A typo'd value (`ture`) is called
out as a typo rather than reported as a confident ON — it resolves to on, which is
fail-closed but almost never what was meant.

The resolution runs through `vmware_policy.read_only_status()` rather than a local
copy of the precedence chain: a doctor that disagrees with the gate it reports on is
worse than no doctor. Requires `vmware-policy>=1.8.1`.

## v1.8.0 (2026-07-18) — read-only mode, working policy defaults, declared environments

Family release driven by [VMware-AIops#31](https://github.com/vmware-skills/VMware-AIops/issues/31),
where an operator running Llama 3.3 70B (Goose / OpenShift AI, on-prem H100) had to
hand-write 17 prompt guardrails to make tool calling reliable. A prompt is advisory — a
model can ignore it. Every guardrail that could move into the harness has.

### Added
- **Read-only mode.** Set `VMWARE_READ_ONLY=true` (or `VMWARE_<SKILL>_READ_ONLY`, or
  `read_only: true` in config.yaml) and every write tool is removed from the MCP registry
  at start-up. `list_tools()` never offers them, so the model cannot call what it cannot
  see. **Off by default** — nothing changes unless you turn it on. Fail-closed: if the
  mode is requested but cannot be guaranteed, the server refuses to start rather than
  running open.
- **`environment:` on each config target**, declaring which environment it is
  (production / staging / lab). Policy rules scope by this value.

### Added — list results now state whether they are complete

Every `[READ]` list tool returns the family envelope instead of a bare array:

    {"items": [...], "returned": 50, "limit": 50, "total": 213,
     "truncated": true, "hint": "Showing 50 of 213. Raise limit or narrow the query..."}

This closes the reported failure where long responses were summarised as "no data
returned": a bare list gives a model no way to tell a complete answer from page one, so
it guessed. `truncated: false` now positively states completeness — including when
`items` is empty, which means "checked, found none", not "the call failed".

> **Correction (v1.8.6).** The sentence "instead of a bare array" above is true
> of most tools converted family-wide, and false of exactly four. One of them
> is in this repo.
>
> (The four were established by an AST key-loss diff over every returning
> function in all twelve repos, mutation-verified in both directions. The
> total converted count is not restated here because it was never verified to
> the same standard — and a correction is the wrong place for a number
> nobody checked.)
>
> **`list_virtual_machines` (ops: `list_vms`) was never a bare array.** Before
> v1.8.0 it returned a keyed dict — `{total, mode, vms, hint}` — and the
> conversion renamed `vms` to `items`. That is a different kind of break from
> the other 51. A bare-array caller doing `result[0]` gets an immediate
> `KeyError` on a dict and finds out at once; a caller doing
> `result.get("vms", [])` kept running and silently saw zero VMs. In a
> monitoring tool an empty VM list does not read as a failure — it reads as
> "there are no VMs".
>
> If you read this section when v1.8.0 shipped, checked `list_virtual_machines`,
> saw a keyed dict and concluded the change did not apply to you: it did. The
> count in the bullet below is the tell — 19 tools are listed as converted, but
> 20 ops functions return the envelope. `list_vms` is the one missing from the
> count, and it was left out of the prose for the same reason.
>
> **v1.8.6 restores `vms`** as a deprecated alias pointing at the *same list
> object* as `items` (not a copy — copies drift). It is removed in 2.0. Migrate
> to `items`.
>
> The other three, for anyone running more of the family: `list_tkc_clusters`
> (`clusters` → `items`) and `list_namespace_storage_usage` (`pvcs` → `items`,
> `pvc_count` deleted outright) in vmware-vks, and `list_vm_tags`
> (`tags` → `items`) in vmware-nsx-security.

- **19 tool(s) converted** across ops, MCP and CLI. 17 of 19 report a real `total` (the collection is enumerated, then sliced).
  `get_events` and `host_log_scan` deliberately report `total: null` — vCenter's event
  collector and the log tail each apply their own bounds, so the full size is genuinely
  unknown. A null total is the honest answer; inventing one would turn an uncertainty
  into a confident claim.

### Changed — migration, read this
- **Approval tiers now actually run.** They shipped in v1.6.0 but the engine only ever
  read `~/.vmware/rules.yaml`, and a fresh install has no such file — so every deny rule,
  maintenance window and approval tier had been inert on every install that never
  hand-authored one. A packaged baseline now loads when you have written no rules of your
  own. Writes at medium risk and above are stamped with their tier in the audit log;
  irreversible work and guest execution against a target declared `production` require a
  named approver via `VMWARE_AUDIT_APPROVED_BY`.
- **`environment:` will become required for writes.** Today a state-changing operation
  against a target that declares none still runs and logs a warning. **The next major
  release refuses it.** Declare it now and that upgrade is a no-op:

      targets:
        prod-vc01:
          host: vc01.corp.local
          environment: production

  Read-only operations are never affected, in this release or the next. Check what applies
  to your targets before upgrading: `vmware-audit policy --operation vm_delete --env <env>`.

### Fixed
- **Policy glob patterns with a leading wildcard silently matched nothing.** A rule written
  `operations: ["*_delete"]` parsed fine, read correctly, and never fired — only a trailing
  `*` was honoured. Now full glob matching, for operations and environments alike.
- Config-path overrides (`VMWARE_<SKILL>_CONFIG`) are honoured when reading `read_only`
  and `environment`, so a setting in a custom config file is no longer silently ignored.

### Notes
- Requires `vmware-policy>=1.8.0`; publish that package first.
- `vmware-audit policy` reports which rules are in force and where they came from —
  including the case where your rules file exists but failed to parse, which previously
  looked identical to "policy is working".

### Added
- `references/agent-guardrails.md` — the canonical guide to operating the family
  with a local or small model: which guardrails the harness now enforces for you,
  a copy-pasteable system prompt for the rest, and the observed failure modes of
  Llama 3.3 70B against these tools. Adapted with thanks from the reporter's own
  working configuration.
- This skill has no write tools, so the read-only gate withholds nothing — it is
  wired up anyway so "zero write tools" is provable rather than merely documented.

### Fixed — pre-release review (2026-07-19)

- **Two tool descriptions named tools that do not exist.** `vm_investigation_bundle`
  told the model to "get the name from `list_vms`" and described itself as composing
  `get_vm_info + list_snapshots + get_alarms + get_vm_performance`. Those are internal
  ops function names; the callable tools are `list_virtual_machines`, `vm_info`,
  `vm_list_snapshots`, `get_alarms` and `vm_performance`. A teaching error that names an
  uncallable tool teaches the wrong thing.

## v1.7.7 (2026-07-17) — session-probe eviction fix + mcp 1.28.1

Family fix pack — no new tools, no schema changes.

### Fixed
- **Dead cached vCenter sessions were never evicted** (external fork report,
  VMware-AIops PR #32). The liveness probe's handler was
  `except (vmodl.fault.NotAuthenticated, Exception)` — but
  `vmodl.fault.NotAuthenticated` does not exist in pyVmomi (the real class
  lives under `vim.fault`), and except-tuples are evaluated at catch time, so
  the handler raised `AttributeError` instead of evicting. A long-running MCP
  server whose session idled out then permafailed every call until restart,
  surfacing the misleading `AttributeError: NotAuthenticated` instead of the
  real error. The probe now also treats a `None` `currentSession`
  (expired-token shape) as dead. Three regression tests pin the probe shapes
  (raise → evict + reconnect, None → evict + reconnect, live → cache reuse),
  and family_smoke gained a static check banning the nonexistent class.

### Security
- Lockfile bumps `mcp` to **1.28.1**, clearing three GHSA HIGH advisories
  against the MCP Python SDK (WebSocket Host/Origin validation, HTTP
  transport principal verification, experimental task-handler cross-client
  access). stdio-only servers are not directly exposed, and installs resolve
  `mcp` fresh from PyPI — this mainly matters for from-source checkouts.

## v1.7.6 (2026-07-14) — object-centered investigation bundles + cross-vCenter attention

Extends the issue #31 triage work from "is anything on fire?" to "what is happening
around *this* object?" — the object-centered drill-down juanpf-ha asked for.

### Added
- **Object investigation bundles** (read-only; surface 23 → 27). Three new MCP tools —
  `vm_investigation_bundle`, `host_investigation_bundle`, `datastore_investigation_bundle`
  — each answers "what is happening around this object?" in ONE call that *correlates*
  the object with its surrounding infrastructure and recent history: state, the
  host/cluster/datastores around it, snapshots, alarms (across every related scope),
  live performance, and a merged, newest-first **event timeline** stitched from the
  object AND its host/cluster/datastores via per-entity `EventFilterSpec.ByEntity`
  queries. Aggregation happens in the tool — the model explains a high-signal result,
  never raw inventory. All cross-object reads are batched (no per-object round-trips,
  issue #31 class).
- **`cross_vcenter_attention` MCP tool** — "what needs attention now?" across EVERY
  configured vCenter, merged into one globally-ranked `top_issues` list (each tagged
  with its `vcenter`) plus a per-target rollup. Degrades gracefully: an unreachable
  target is listed under `unreachable` with a reason and the rest still aggregate.
- **CLI**: `vmware-monitor investigate vm|host|datastore <name>` and
  `vmware-monitor attention`, each with `--hours` and `--html` / `--html-path`. The
  `--html` snapshot is self-contained and offline (no external assets), with drill-down
  detail in native `<details>` sections — collapse/expand with zero JavaScript.

### Changed
- Extracted the shared offline-HTML palette into `ops/_html_base.py` so the
  cluster-health, investigation, and attention renderers stay visually identical.

### Notes
- Point-in-time snapshots — no trend is invented. Strictly read-only.
## v1.7.5 (2026-07-13) — cluster health triage: one-glance summary, top-N issues, offline HTML snapshots

### Added
- **`cluster_health_summary` MCP tool** (read-only; surface 22 → 23). One aggregated
  read answers "is anything on fire?": three batched PropertyCollector passes roll
  hosts, VM power state, live CPU/memory pressure, and triggered alarms up to the
  owning cluster, assign an opinionated `status` (ok/warn/critical) with
  plain-language `attention` reasons, and flatten the individual anomalies into a
  ranked **`top_issues`** focus list (severity → kind → magnitude; capped by
  `top_n`, default 10, with an honest pre-cap `issues_total`). Alarm names are
  resolved in one extra batched call — no per-alarm round-trips (issue #31 class).
  Born from the issue #31 triage discussion.
- **`vmware-monitor summary` CLI** — `--top N`, `--cluster <substr>`, `--no-vms`,
  and `--html` / `--html-path <file>`: renders the same data as an **offline,
  self-contained HTML snapshot** (all CSS inlined, no external assets, light/dark
  aware, every vSphere-sourced value HTML-escaped). Default location
  `~/vmware-health/cluster-health-<vc>-<YYYYMMDD-HHMMSS>.html` — timestamped
  filenames turn the folder into a browsable point-in-time history.
- **Editable display template** `references/health-summary-template.md` — the
  default columns/thresholds plus a worked "add a column" example; every rendered
  view ends with a friendly customization hint.
- Public render helpers (`render_summary_console`, `write_html_snapshot`) so
  companion skills (vmware-aiops) can present the identical view without
  duplicating code.

## v1.7.4 (2026-07-13) — host-check boundary reads batched (issue #31 tail)

### Fixed
- **NTP / services / certificate checks at scale.** `get_ntp_status`,
  `get_host_services`, and `get_certificate_status` already batched each host's
  name + `configManager` reference in one PropertyCollector call, but then read
  the property they actually needed — `serviceInfo` / `certificateInfo`, which
  lives on the referenced `HostServiceSystem` / `HostCertificateManager` managed
  object that a `HostSystem` container view cannot cross — lazily, i.e. one extra
  SOAP round-trip per host (the issue #31 class, one hop removed). A new
  `ops/_collect._collect_objects` helper fetches the boundary property for every
  reference in a single second `RetrievePropertiesEx`, collapsing the per-host N
  into 2 calls total. Output shape unchanged.

## v1.7.3 (2026-07-03) — host_log_scan MCP tool

### Added
- **`host_log_scan` MCP tool** (read-only). The ESXi syslog error scan — recent
  hostd/vmkernel/vpxa lines matching error/warning patterns (error, fail,
  critical, panic, lost access, timeout, …) — was previously only reachable as a
  scanner/CLI path. It's now surfaced as a proper MCP tool with an optional
  single-host filter and a `lines` window; it returns only the matching lines
  (sanitized, injection-guarded), so output stays small even on large clusters.
  Requested by @juanpf-ha on issue #31. MCP tool surface 21 → 22.

## v1.7.2 (2026-07-02) — read-path scale beyond inventory (issue #31 follow-up)

### Fixed
- **All monitoring read paths at scale.** The v1.7.1 PropertyCollector fix
  covered inventory only. Snapshot aging (heavy per-VM `layoutEx`), VM/host
  performance, active alarms, host hardware/services status, certificate/NTP
  status, datastore/resource-pool capacity, and host-log scan each walked a
  container view reading lazy properties per object — N+1 SOAP round-trips that
  timed out on large vCenters. All now batch via a shared `PropertyCollector`
  helper (`ops/_collect.py`). Output shape unchanged.

## v1.7.1 (2026-07-02) — large-inventory scale fix (PropertyCollector, issue #31)

### Fixed
- **Large-inventory scale (GitHub issue #31 on VMware-AIops).** Read-only
  inventory tools (`list_virtual_machines`, `list_esxi_hosts`,
  `list_all_datastores`, `list_all_clusters`, `list_all_networks`, and
  `find_vm_by_name`) walked a container view and then read pyVmomi *lazy*
  properties per object (`vm.config.hardware.numCPU`, `vm.runtime.host.name`,
  `len(host.vm)`, per-VM `folder_path` walk …) — each a separate SOAP round-trip.
  On large vCenters (thousands of VMs / hundreds of hosts) this meant tens of
  thousands of round-trips, so even `limit=20` queries timed out. All of these
  now fetch every needed property in a single `PropertyCollector.RetrievePropertiesEx`
  call (paged via continuation tokens); `folder_path` is resolved from a batched
  folder map. Output shape is unchanged. Same root cause reported against
  VMware-AIops by juanpf-ha (~8,000-VM / ~340-host environment); fixed here in
  the sibling read-only skill too.

## v1.7.0 (2026-06-27) — guided onboarding + teaching auth errors

### Added
- **`vmware-monitor init` — interactive first-run setup wizard.** Prompts for host /
  username / password and writes `config.yaml` + `.env` for you. The password is
  stored grep-safe (`b64:`, never plaintext on disk) and `.env` is locked to
  0600, then the connection is verified. Replaces the manual "mkdir + cp
  config.example.yaml + edit YAML + chmod 600" dance.
- **10 new read-only monitoring tools (MCP 11 → 21).** Real-time host/VM
  performance (PerfManager: CPU/mem/disk/net), inventory-wide snapshot aging &
  sprawl, ESXi certificate expiry, license usage/expiry, NTP config health,
  datastore thin-provisioning over-commit, resource-pool usage, in-flight tasks,
  and active sessions — all strictly read-only. Honest about limits: no
  fabricated trends, and NTP live-offset is documented as not exposed by the
  SOAP API.

### Changed
- `doctor` now points to `vmware-monitor init` when config/credentials are missing
  (previously suggested a command that did not exist), keeping the manual steps
  as a fallback.
- Authentication and TLS failures now print a teaching message naming the exact
  file and env var to fix (`~/.vmware-monitor/.env` password var, `config.yaml`
  username) plus a `verify_ssl: false` hint for self-signed labs.

## v1.6.1 (2026-06-24)

### Added
- **`.env` passwords are auto-obfuscated to a grep-safe `b64:` form** on first
  load and decoded transparently at runtime — plaintext no longer sits in
  `~/.<skill>/.env` for a casual `grep` to find. Values are read/written through
  python-dotenv's own parser, so the stored secret never drifts from the
  configured one (handles quotes, inline comments, trailing whitespace, and a
  password that literally starts with `b64:`). **Obfuscation, not encryption** —
  for real at-rest secrecy, inject the password from a secret manager instead of
  storing `.env`. New regression suite (10 cases) covers dotenv parity, the
  `b64:`-prefixed edge case, idempotency, and 0600 preservation.

## v1.6.0 (2026-06-22) — family alignment + harness trust architecture

No skill code changes. Aligns to the v1.6.0 family release and automatically picks up the
vmware-policy 1.6.0 governance upgrades (token/runaway budget guard, audit accountability fields,
graduated-autonomy risk tiers) on next install. Read-only skill — no undo tokens applicable.

## v1.5.39 (2026-06-22) — family version alignment

No code changes. Version bump to stay aligned with the v1.5.39 family release
(AIops snapshot-delete async + honest-timeout token-burn fix; Storage datastore-browse timeout fix).

## v1.5.38 (2026-06-12) — release alignment

No functional changes — version bumped to keep the VMware skill family aligned at v1.5.38.

## v1.5.37 (2026-06-12) — backlog: wire up advertised health tools

### Added
- `health sensors`, `health services`, and `inventory networks` CLI commands + read-only MCP tools — these
  were implemented but unreachable while the help text advertised them. Tool count 8 → 11 (all read-only). (#16)

### Fixed
- Docs no longer reference a nonexistent `vmware-monitor init`; setup instructions corrected. (#17)
- Removed two orphan lookup helpers with no callers.

## v1.5.36 (2026-06-12) — MCP error-shape fix, resilient daemon, no false "all clear"

### Fixed
- **Five MCP tools lost their teaching hint to structured-output validation** — list-returning tools
  returned an error dict, which FastMCP rejected as a ToolError; error shapes now match annotations so
  the hint survives.
- **`get_recent_events` no longer reports "no events" on a real failure** — only the standalone-ESXi
  `NotSupported` case maps to empty; auth/network errors are raised.
- **Daemon PID/scan ordering fixed** — a crash in the first scan no longer leaves a stale PID file
  that makes `daemon status` lie; one bad log write no longer discards a scan cycle.
- **Audit-write failure degrades to a stderr warning** instead of killing read commands.
- `doctor` no longer recommends a nonexistent `init` command; CLI commands print teaching errors
  instead of tracebacks; atexit Disconnect guarded.

## v1.5.35 (2026-06-10) — security hardening: safe errors, webhook & PID hygiene

### Fixed
- **MCP tools route errors through `_safe_error()`** (no raw exception text to the agent).
- **Audit** dir 0700 / log 0600; **PID-file** directory created 0700.
- **Webhook** response bodies CR/LF-stripped before logging.

This release aligns the whole family back to a single version (1.5.35); vmware-policy and vmware-pilot return to the shared number after sitting at 1.5.22.

## v1.5.32 (2026-06-08) — Sensor health fix + missing snapshot-list MCP tool added

### Fixed
- Hardware sensors: health from `healthState.key` (green/yellow/red) — the
  previous code reported the sensor category as its status. Sensor type kept
  as a separate column.
- Event severity sets: `DVPortgroupReconfiguredEvent` casing (never matched).

### Added
- `vm_list_snapshots` MCP tool — the CLI had `vm snapshot-list` but the MCP
  server never registered it; docs claimed 8 tools while 7 existed (CLI/MCP
  parity). All 8 tools remain strictly read-only.

### Tests
- vim-attribute conformance regression (shared family defense); stale
  hardcoded repo path in the zero-destructive-code test fixed.

## v1.5.30 (2026-06-07) — Family version alignment

No functional changes. Version-alignment release with the v1.5.30 family
(tool description quality + NSX fixes in sibling skills).

## v1.5.29 (2026-05-29) — `--folder-filter` CLI flag (CLI/MCP Parity)

### New
- `vmware-monitor inventory vms --folder-filter <pattern>` now exposes the case-insensitive folder-path filter that has been available via MCP since v1.5.21. Closes the CLI/MCP exposure asymmetry flagged in CLAUDE.md 踩坑 #34.
- Table title shows `[folder~<pattern>]` marker when filter is active.

### Tests
- 7 new unit tests in `tests/test_folder_filter.py` covering: no-filter pass-through, prefix/case-insensitive/substring matches, no-match empty result, intersection with `power_state`, and CLI `--help` smoke containing `--folder-filter`.

### Documentation
- `references/cli-reference.md` drops the "MCP-only parameter" caveat and documents `--folder-filter` flag.
- `references/capabilities.md` updates the `folder_filter` parameter row to "CLI `--folder-filter`, MCP `folder_filter`".

## v1.5.28 (2026-05-20)

**Fix `subclass() arg 1 must be a class` in goose/old mcp environments** —
v1.5.25–1.5.27 replaced `X | None` with `Optional[X]` but kept
`from __future__ import annotations` at the top of `mcp_server/server.py`.
Under mcp 1.10–1.13 (which Goose and some sandboxes pin), `Tool.from_function`
calls `issubclass(param.annotation, Context)` without resolving forward refs,
so string annotations crash the entire server load. Removed
`from __future__ import annotations` from `mcp_server/server.py` so annotations
are real classes; verified all tools load under mcp 1.10 and 1.14.

Traceback location: `mcp/server/fastmcp/tools/base.py:67`. CLAUDE.md 踩坑 #33
updated. family_smoke.sh Check 4b now installs `mcp==1.10.0` to catch this
regression class.

## v1.5.27 (2026-05-20)

**Loosen Python requirement: now supports Python >= 3.10** — v1.5.25/26 fixed
the PEP 604 root cause in MCP tool signatures (Optional[X] instead of X | None),
but kept `requires-python = ">=3.11"` and a 3.11 hard guard in `mcp_cmd`. Both
relaxed to 3.10 so users on Python 3.10 (e.g. Goose default sandbox, Ubuntu
22.04 system python) can install and run directly without a Python upgrade.

- `pyproject.toml`: `requires-python = ">=3.10"` (was `>=3.11`; VMware-VKS
  was `>=3.12`, now also `>=3.10` for family alignment).
- `<pkg>/cli.py` `mcp_cmd()`: version guard now triggers on `< (3, 10)`.
- Behavior on Python 3.10 matches 3.11/3.12 — the Optional[X] fix from v1.5.25
  is what actually enables this; this release just stops blocking installs.

---

## v1.5.26

**Family-wide MCP server fix — Python 3.10 compatibility (踩坑 #33)** — `vmware-monitor mcp`
crashed at decorator time on Python 3.10 with `subclass() arg 1 must be a class`.
Root cause: `mcp_server/server.py` used PEP 604 `X | None` in tool signatures
plus `from __future__ import annotations`; on Python 3.10 + older mcp/pydantic
combos, `typing.get_type_hints()` evaluates `"str | None"` to a
`types.UnionType` instance, which FastMCP/Pydantic then feeds to `issubclass()`.
Reported by a goose user (qwen3.6:27, Python 3.10).

- `mcp_server/server.py`: all `X | None` → `Optional[X]`; ops layer untouched.
- `<pkg>/cli.py` `mcp_cmd()`: hard guard — exits with installation fix command
  if Python < 3.11 (defense in depth, our actual lower bound).
- `pyproject.toml`: `mcp[cli]>=1.10,<2.0` (was `>=1.0`) so uv doesn't pick
  an ancient version that has the same issubclass bug.

**Tooling — family smoke gains MCP schema-build check** — `scripts/family_smoke.sh`
new Check 4b runs `asyncio.run(mcp.list_tools())` per skill, forcing FastMCP to
build Pydantic models for every declared tool. Supports both module-level `mcp`
and `build_server()` factory patterns.

**Docs — CLAUDE.md gains 踩坑 #33 (PEP 604 / Python 3.10) and #34 (CLI/MCP exposure parity).**

---

## v1.5.24 (2026-05-19)

**Family version alignment** — no code changes in this skill. Bumped together
with VMware-AIops and VMware-VKS, which received a pyVmomi 8.x `ManagedObject`
setattr fix (踩坑 #32). `family_smoke.sh` now enforces the no-setattr rule
across all 9 skills.

## v1.5.23 (2026-05-19)

**VCF 9.0 / 9.1 compatibility declared** — family-wide docs sync.

- **docs:** README + `references/capabilities.md` version-compatibility tables now explicitly list vSphere 9.0 / 9.0U1 / 9.1 as ✅ Full. pyVmomi 8.0.3+ (currently pinned `<10.0`) continues to work against vSphere 9 SOAP API; all 8 read-only tools remain functional.
- **docs:** Added `Official Broadcom References` pointer to [VCF Python SDK](https://developer.broadcom.com/sdks), [REST API portal](https://developer.broadcom.com/xapis), and [CLI tools](https://developer.broadcom.com/tools).
- **align:** Family v1.5.23 — all 9 skills tracking VCF 9.0 / 9.1 compatibility declaration.

## v1.5.22 (2026-05-08)

**Family alignment** — no source changes in this skill.

- **align:** Tracks v1.5.22 family bump driven by Smithery onboarding for vmware-avi / vmware-harden / vmware-pilot.

## v1.5.21 (2026-05-08)

**Feature**: Added `folder_path` field to VM inventory and `folder_filter` parameter for case-insensitive folder-tree search (community contribution from @gavinlinasd, PR #11).

- **feat:** `list_vms()` and `get_vm_info()` now return a `folder_path` field showing each VM's vCenter inventory folder path (e.g. `/Colocation/Colo - ISER`). The path is also added to compact-mode output.
- **feat:** New `folder_filter` parameter on `list_vms()` performs case-insensitive substring matching against `folder_path` — e.g. `folder_filter="Colocation"` returns VMs anywhere under any Colocation folder, including nested subfolders.
- **feat:** `folder_path` added to `_VM_SORT_KEYS` so VMs can be sorted by folder.
- **test:** 5 new unit tests for the `folder_path` helper covering root, single-level, nested, datacenter-name handling, and no-parent edge cases.
- **deps:** Bumped `python-multipart` 0.0.26 → 0.0.27 (transitive, fixes GHSA HIGH DoS via unbounded multipart headers).

## v1.5.20 (2026-05-08)

**Family alignment** — no source changes in this skill.

- **align:** Tracks v1.5.20 family bump driven by vmware-nsx-security and vmware-aria PyPI README `mcp-name:` ownership marker fix required by MCP Registry validation. Other 7 skills already had the marker; this release re-publishes them to keep the family version aligned per CLAUDE.md policy.
- **registry:** All 9 skills now registered on registry.modelcontextprotocol.io as `isLatest=true`.

## v1.5.19 (2026-05-06)

**Family alignment** — no source changes in this skill.

- **build:** Bumped `requires-python` from `>=3.10` to `>=3.11` (regression eval uses `tomllib`).
- **smoke:** Family `scripts/family_smoke.sh` adds Check 3b — recursive `--help` on every subcommand to surface broken lazy imports (yjs review 2026-05-06; 踩坑 #27).
- **align:** Tracks v1.5.19 fixes in vmware-nsx (CRITICAL CLI imports), vmware-vks (ApiClient leak), vmware-harden (Twin indexes + LEFT JOIN), vmware-policy (approval gate + singleton lock).

## v1.5.18 (2026-05-02)

**Family alignment + tooling normalization** — no source changes in this skill.

- **dev:** Migrated `[project.optional-dependencies] dev` → `[dependency-groups] dev` (PEP 735) so `uv sync --group dev` works uniformly across the family. Canonical set: `pytest>=8.0,<10.0`, `pytest-cov`, `ruff`.
- **test:** New `tests/eval/regression/test_release_blockers.py` (5 evals) catches the v1.5.x release blockers — missing `mcp_server` in wheel, AST-detected unimported runtime names, Typer app load failure, module import errors. Run via `pytest tests/eval/regression/`.
- **align:** Family version bump to v1.5.18.

## v1.5.17 (2026-05-01)

**Family alignment** — no source changes in this skill.

This release tracks vmware-pilot v1.5.17 (new `investigate_alert` template + `review_workflow` MCP tool + `parallel_group` step type) and vmware-policy v1.5.17 (L5 pattern matcher integrated into `@vmware_tool`). Both work with the existing skill MCP surface unchanged.

- **align:** Family version bump to v1.5.17.

## v1.5.16 (2026-04-30)

**Enterprise Harness Engineering alignment** — adapted from the Linkloud × addxai framework articles ([part 1](https://mp.weixin.qq.com/s/hz4W7ILHJ1yz_pG0Z1xP-A), [part 2](https://mp.weixin.qq.com/s/F3qYbyB3S8oIqx-Y4BrWNQ)).

- **docs:** New `references/investigation-protocol.md` — causal-chain root cause analysis protocol shared with aiops/aria. Monitor serves as the read-only data source for diagnostic chains.
- **docs:** "Automation Level Reference" section in `references/capabilities.md` — clarifies that monitor is L1/L2 only by code-level design.
- **docs:** Common Workflows in `SKILL.md` enriched with judgment ("alarms tell you what vCenter decided is wrong, events tell you what happened — they diverge").
- **align:** Family version bump to v1.5.16.

## v1.5.15 (2026-04-29)

**UX improvements from real user feedback**

- **feat:** New top-level CLI subcommand `vmware-monitor mcp` starts the MCP server. Single command, single binary on PATH after `uv tool install vmware-monitor` — no more `uvx --from`, no PyPI re-resolve, no TLS-proxy issues.
- **feat:** Default `verify_ssl: true` on new targets (was `false`). Self-signed cert environments must now opt in explicitly with `verify_ssl: false` in `config.yaml`.
- **docs:** README, SKILL.md, setup-guide.md, and all `examples/mcp-configs/*.json` switched to `command: "vmware-monitor"`, `args: ["mcp"]`. uvx form moved to fallback section with TLS-proxy troubleshooting note.
- **compat:** Legacy `vmware-monitor-mcp` console script kept — existing user configs continue to work unchanged.

## v1.5.14 (2026-04-21)

**Bug fixes from code review by @yjs-2026 (follow-up)**

- **fix:** `health.py` — container views in `get_active_alarms`, `get_host_hardware_status`, `get_host_services` now wrapped in try/finally to prevent resource leaks on exception

## v1.5.13 (2026-04-21)

**Bug fixes from code review 2026-04-20**

- **fix:** `log_scanner.py` — `BrowseDiagnosticLog` now probes total line count first, then reads last N lines correctly (was passing line count as start offset)

## v1.5.12 (2026-04-17)

- Align with VMware skill family v1.5.12 (security & bug fixes from code review by @yjs-2026)

## v1.5.11 (2026-04-17)

- Align with VMware skill family v1.5.11 (AVI 22.x fixes from @timwangbc)

## v1.5.10 (2026-04-16)

- Security: bump python-multipart 0.0.22→0.0.26 (DoS via large multipart preamble/epilogue)
- Align with VMware skill family v1.5.10

## v1.5.8 (2026-04-15)

- Align with VMware skill family v1.5.8 (NSX/AVI/Aria/AIops bug fixes)

## v1.5.7 (2026-04-15)

- Align with VMware skill family v1.5.7 (Pilot `__from_step_N__` fix + VKS SSL/timeout fix)

## v1.5.6 (2026-04-15)

- Fix: CRITICAL — `mcp_server` module missing from PyPI wheel (ModuleNotFoundError when running vmware-monitor-mcp). Added hatch packages config to pyproject.toml
- Align with VMware skill family v1.5.6

## v1.5.5 (2026-04-15)

- Align with VMware skill family v1.5.5

## v1.5.4 (2026-04-14)

### Security Updates

- **pytest CVE-2025-71176**: Upgraded pytest 9.0.2 → 9.0.3 (insecure tmpdir handling)
- **Dependencies**: Updated rich version constraint from <15.0 to <16.0 for compatibility
- **Alignment**: Sync with VMware skill family v1.5.4 release

## v1.5.0 (2026-04-12)

### Anthropic Best Practices Integration

- **[READ]/[WRITE] tool prefixes**: All MCP tool descriptions now start with [READ] or [WRITE] to clearly indicate operation type
- **Read/write split counts**: SKILL.md MCP Tools section header shows exact read vs write tool counts
- **Negative routing**: Description frontmatter includes "Do NOT use when..." clause to prevent misrouting
- **Broadcom author attestation**: README.md, README-CN.md, and pyproject.toml include VMware by Broadcom author identity (zhouwei008@gmail.com) to resolve Snyk E005 brand warnings

### Monitor-specific

- **limit parameters**: list_esxi_hosts, list_all_datastores, list_all_clusters, get_alarms now support limit parameter
- **Workflow failure branches**: Daily health check and VM investigation workflows include error handling steps

## v1.4.9 (2026-04-11)

- Fix: require explicit VMware/vSphere context in skill routing triggers (prevent false triggers on generic "clone", "deploy", "alarms" etc.)
- Fix: clarify vmware-policy compatibility field (Python transitive dep, not a required standalone binary)

## v1.4.8 (2026-04-09)

- Security: bump cryptography 46.0.6→46.0.7 (CVE-2026-39892, buffer overflow)
- Security: bump urllib3 2.3.0→2.6.3 (multiple CVEs) [VMware-VKS]
- Security: bump requests 2.32.5→2.33.0 (medium CVE) [VMware-VKS]

## v1.4.7 (2026-04-08)

- Fix: align openclaw metadata with actual runtime requirements
- Fix: standardize audit log path to ~/.vmware/audit.db across all docs
- Fix: update credential env var docs to correct VMWARE_<TARGET>_PASSWORD convention
- Fix: declare .env config and vmware-policy optional dependency in metadata

# Release Notes

<!-- weekly-highlights:2026-12-07:start -->
## This week — 7–13 December 2026

Based on main and published releases at the time of this update.

- Released 2.7.0: read-only migration assessment with readiness, dependencies and waves; explicit snapshot read failures remain unmeasured, and zero-host patch compliance is unknown.
- Added a read-only HyperArmor deployment summary (36 MCP tools total). Fleet counts are context, not proof of asset protection.
- The earlier 2.6.5 release attributes health events to objects, treats successful DRS migrations as informational, and stops warning on thin provisioning alone. Real 8.0.3 migration checks covered 14 VMs; destination compatibility and seven coverage gaps remain explicit.

### 中文

- 发布 2.7.0：新增只读迁移评估，提供就绪状态、依赖与波次；快照读取失败保留为未测量，零主机集群的补丁合规保留为未知。
- 新增只读 HyperArmor 部署摘要，MCP 工具共 36 个。机群计数仅为上下文，不证明资产已受保护。
- 本周较早发布的 2.6.5 为健康事件补充对象，将成功 DRS 迁移归为信息级，不再仅因精简置备超配而告警。8.0.3 真机迁移检查覆盖 14 台 VM，目标平台兼容性和七项覆盖缺口仍单列。
<!-- weekly-highlights:2026-12-07:end -->

## v1.4.5 — 2026-04-03

- **Security**: bump pygments 2.19.2 → 2.20.0 (fix ReDoS CVE in GUID matching regex)
- **Infrastructure**: add uv.lock for reproducible builds and Dependabot security tracking


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.4.0 — 2026-03-29

### Architecture: Unified Audit & Policy

- **vmware-policy integration**: All MCP tools now wrapped with `@vmware_tool` decorator
- **Unified audit logging**: Operations logged to `~/.vmware/audit.db` (SQLite WAL), replacing per-skill JSON Lines logs
- **Policy enforcement**: `check_allowed()` with rules.yaml, maintenance windows, risk-level gating
- **Sanitize consolidation**: Replaced local `_sanitize()` with shared `vmware_policy.sanitize()`
- **Risk classification**: Each tool tagged with risk_level (low/medium/high) for confirmation gating
- **Agent detection**: Audit logs identify calling agent (Claude/Codex/local)
- **New family members**: vmware-policy (audit/policy infrastructure) + vmware-pilot (workflow orchestration)


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.3.1 — 2026-03-27

### Family expansion: NSX, NSX-Security, Aria

- Added vmware-nsx, vmware-nsx-security, vmware-aria to companion skills routing table
- README updated with complete 7-skill family table
- vmware-aiops is now the family entry point (`vmware-aiops hub status`)


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.3.0 — 2026-03-26

### Docs / Skill optimization

- SKILL.md restructured with progressive disclosure (3-level loading)
- Created `references/` directory: cli-reference.md, capabilities.md, setup-guide.md
- Added trigger phrases to YAML description for better skill auto-loading
- Added Common Workflows section (Daily Health Check, Investigate VM, Continuous Monitoring)
- Added Troubleshooting section (5 common issues)
- README.md and README-CN.md updated with Companion Skills, Workflows, Troubleshooting


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.2.3 (2026-03-22)

### Docs / SKILL.md restructure

- Reorder SKILL.md: tool table and Quick Install first, routing table last — improves Skills.sh/ClawHub page readability.


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.2.1 (2026-03-22)

### Skill Routing / Skill 智能路由推荐

- SKILL.md 新增 **Related Skills — Skill Routing** 路由表：遇到存储相关请求推荐 vmware-storage，遇到 VM 操作需求推荐 vmware-aiops。
- Added **Related Skills** routing table to SKILL.md: recommends vmware-storage for storage tasks, vmware-aiops for VM lifecycle operations.


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.2.0 (2026-03-21)

### mcp-config install — Auto-write Agent Config / 自动写入 Agent 配置

- **`vmware-monitor mcp-config install --agent <name>`** — Directly writes MCP server config into the target agent's config file.
  直接将 MCP server 配置写入目标 Agent 的配置文件，无需手动编辑 JSON/YAML。
  - Supports: claude-code, cursor, goose, continue, vscode, localcowork, mcp-agent / 支持 7 种 Agent
  - JSON merge (non-destructive) + auto-backup on conflict / JSON 合并（非破坏性）+ 冲突时自动备份

### Docker One-Command Launch / Docker 一键启动

- **Dockerfile + docker-compose.yml** — Run MCP server without installing Python or venv.
  无需安装 Python 或 venv，一条命令启动 MCP Server。
  ```bash
  docker compose up -d
  ```

### Cursor Integration Guide / Cursor 集成文档

- **`docs/integrations/cursor.md`** — Full guide for using vmware-monitor as a read-only Cursor MCP server.
  完整的 Cursor 集成指南，包含自动安装、手动配置、8 个只读工具说明和排障指南。

**PyPI**: `uv tool install vmware-monitor==1.2.0`


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v1.1.0 (2026-03-21)

> **Version unification release / 版本统一发布**
> All platforms (PyPI, GitHub Release, MCP Registry, Skills.sh, ClawHub, Smithery) now share the same version number starting from v1.1.0.
> 所有平台从 v1.1.0 起统一版本号。

### Doctor & MCP Config Generator / 诊断与配置生成

- `vmware-monitor doctor` — 8-check environment diagnostic / 8 项环境诊断
- `vmware-monitor mcp-config generate --agent <name>` — Generate config for 7 local AI agents / 为 7 种本地 AI Agent 生成配置

### Inventory Enhancements / 资源清单增强

- `list_vms` with limit/sort_by/power_state/fields filtering / 支持过滤、排序、字段选择
- Auto-tiered response for large inventories (>50 VMs) / 大规模环境自动精简返回

### Security Hardening / 安全加固

- Prompt injection protection with boundary markers / Prompt 注入防护（边界标记）
- Bandit security scan: 0 issues / Bandit 安全扫描零问题

### Platform & Integration / 平台与集成

- MCP Registry, Skills.sh, ClawHub, Smithery, Glama, mcp.so, Cline Marketplace published
- Local agent config templates for 7 agents (Claude Code, Cursor, Goose, LocalCowork, mcp-agent, Continue, VS Code Copilot)
- Ollama end-to-end setup guide

**PyPI**: `uv tool install vmware-monitor==1.1.0`


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v0.1.2 (2026-03-05)

### Usage Mode Optimization

- **Platform-aware calling priority**: Claude Code and Cursor users get MCP-first experience (structured tool calls, no interactive confirmation needed). Aider, Codex, Gemini CLI, and local models (Ollama) default to CLI mode for lower context overhead and universal compatibility.

- **Install order update**: Skills.sh (`npx skills add`) is now the primary install method; ClawHub as secondary option.

- **MCP load tip**: Added tip for MCP-native tools to check MCP server status (`/mcp`) before use.

**Files updated**: `skills/vmware-monitor/SKILL.md`, `plugins/.../SKILL.md`, `README.md`, `README-CN.md`


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v0.1.1 (2026-03-03)

### Security Hardening: Prompt Injection Protection

- **Boundary markers**: All vSphere-sourced content (event messages, host logs) is now wrapped in explicit boundary markers (`[VSPHERE_EVENT]...[/VSPHERE_EVENT]`, `[VSPHERE_HOST_LOG]...[/VSPHERE_HOST_LOG]`) so downstream LLM agents can distinguish trusted output from untrusted vSphere data.

- **Comprehensive control character sanitization**: Replaced simple null-byte removal with regex-based stripping of all C0/C1 control characters (except `
` and `	`). Prevents prompt injection via embedded control sequences in vSphere event messages.

- **MCP server documentation**: Added comprehensive module docstring to `mcp_server/server.py` with security considerations (all-read-only tool classification, credential handling, transport security) to resolve Socket "Obfuscated File" audit flag.

- **Security section in SKILL.md**: Added explicit Security section covering read-only design, TLS verification, credential handling, webhook data scope, prompt injection protection, and code review guidance.

- **README safety table updates**: Added Prompt Injection Protection and Webhook Data Scope rows to safety features table in both English and Chinese READMEs.

**Files updated**: `vmware_monitor/scanner/log_scanner.py`, `mcp_server/server.py`, `skills/vmware-monitor/SKILL.md`, `plugins/.../SKILL.md`, `README.md`, `README-CN.md`


## v1.4.6 — 2026-04-06

- fix: remove suspicious content from SKILL.md for ClawHub clean scan

---

## v0.1.0 (2026-02-28)

**Initial release — Read-only VMware monitoring with code-level safety.**

Extracted from [VMware-AIops](https://github.com/vmware-skills/VMware-AIops) as an independent repository. Zero destructive code paths — no power, create, delete, reconfigure, snapshot mutate, clone, or migrate operations exist in the codebase.

### Features

- **Inventory**: List VMs, ESXi hosts, datastores, clusters
- **Health & Monitoring**: Active alarms, recent events (50+ event types), hardware sensors, host services
- **VM Info**: Detailed VM information and snapshot listing (read-only)
- **Scheduled Scanning**: APScheduler daemon with configurable intervals, alarm + event + host log scanning
- **Notifications**: JSONL structured logs, Slack/Discord webhook alerts
- **Audit Trail**: All queries logged to `~/.vmware-monitor/audit.log` (JSONL)
- **Multi-target**: Sequential scanning across all configured vCenter/ESXi targets
- **MCP Server**: 7 read-only tools via Model Context Protocol (FastMCP)
- **CLI**: `vmware-monitor` with inventory, health, vm, scan, daemon subcommands

### AI Platform Support

- Claude Code (native plugin + marketplace)
- OpenAI Codex CLI (AGENTS.md)
- Aider / Continue CLI (AGENTS.md)
- Gemini CLI (AGENTS.md)
- Trae IDE (AGENTS.md)
- Kimi Code CLI (AGENTS.md)
- MCP Server (Smithery / Claude Desktop / Cursor)

### Safety

- **Code-level isolation**: No destructive functions or pyVmomi write API calls in the codebase
- **Automated verification**: `test_no_destructive_code.py` checks 40+ destructive patterns
- **PR template**: Read-Only Verification checklist required for all pull requests
- **Credential security**: `.env` with `chmod 600`, config-based connections, zero password exposure

### Configuration

- Independent config directory: `~/.vmware-monitor/`
- YAML-based multi-target configuration
- Environment variable passwords: `VMWARE_{TARGET_NAME}_PASSWORD`
- SSL self-signed certificate support

### Compatibility

| vSphere Version | Support |
|----------------|---------|
| 8.0 / 8.0U1-U3 | Full |
| 7.0 / 7.0U1-U3 | Full |
| 6.7 | Compatible |
| 6.5 | Compatible |

Requires Python >= 3.10, pyVmomi >= 8.0.3.0.

### Included change local SP-1/2/3 candidate — 2026-12-01

Added conservative catalog/four-fact report metadata and existing nested vLCM read regression. No official VMSA matrix additions, runtime claim, new remote endpoint or release.

本地未发布候选：目录/四事实限制与既有nested只读回归；不新增未核VMSA矩阵、运行承诺、远端接口或发版。

Unreleased: event object column; successful DRS migrations informational; thin overcommit alone no longer raises attention. Actual datastore usage >=90% remains a local capacity heuristic.
未发布：事件增加对象列；DRS 成功迁移归信息级；精简置备超配本身不触发 attention，实际使用率 >=90% 保留工具自身容量提示。
