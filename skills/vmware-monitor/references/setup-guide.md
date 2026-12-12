# Setup Guide

## Install

All install methods fetch from the same source: [github.com/vmware-skills/VMware-Monitor](https://github.com/vmware-skills/VMware-Monitor) (MIT licensed). We recommend reviewing the source code before installing.

```bash
# Via PyPI (recommended for version pinning)
uv tool install vmware-monitor==2.6.5

# Via Skills.sh (fetches from GitHub)
npx skills@1.7.6 add vmware-skills/VMware-Monitor#v2.6.5

# Via ClawHub (fetches from ClawHub registry snapshot of GitHub)
clawhub install @zw008/vmware-monitor --version 2.6.5
```

The installer is pinned to `skills@1.7.6` (Node.js >=22.20.0); the repository tag separately selects the skill revision. Review the installer and its dependencies before running it. Pinning the top-level package does not lock its dependency graph. Alternative: use the release-tagged manual copy below.

### Claude Code

`npx skills add` and `clawhub install` both place the skill in Claude Code's skills
directory. To install it manually from a clone:

```bash
mkdir -p ~/.claude/skills/vmware-monitor
cp -r skills/vmware-monitor/. ~/.claude/skills/vmware-monitor/
```

For tool access (not just skill context), register the MCP server:

```bash
claude mcp add vmware-monitor -- vmware-monitor mcp
```

## What Gets Installed

The `vmware-monitor` package installs a Python CLI binary — read-only toward vSphere — and its dependencies (pyVmomi, Click, Rich, APScheduler, python-dotenv). No background services, daemons, or system-level changes are made during installation. The scheduled scanner (`daemon start`) only runs when explicitly started by the user.

### What "read-only" covers, and what it writes locally

"Read-only" is a claim about vCenter/ESXi: no code path changes their state. On
vCenter the skill opens only its own login session (SOAP, plus a REST session for
the three vSphere 9.1 REST tools) and short-lived query handles — container views
and a task-history collector — that it releases after use.

It does write to the local machine — by default under your home directory:

| Path | Written by | When |
|---|---|---|
| `~/.vmware-monitor/config.yaml`, `~/.vmware-monitor/.env` | `vmware-monitor init` | Once, when you run it (`.env` is set to 0600) |
| `~/.vmware-monitor/.env` (rewritten in place) | Every run | Only if it holds a plaintext `*_PASSWORD`: the value is rewritten as `b64:` (see below) |
| `~/.vmware/audit.db` (SQLite; `OPS_HOME` moves it) | vmware-policy | Every MCP tool call, remote CLI call, daemon target scan and webhook send |
| `~/.vmware-monitor/audit.log` (JSON Lines) | CLI | Every CLI query command |
| `~/vmware-health/*.html` | `summary` / `investigate` / `attention` | Only with `--html` (or `--html-path <file>`) |
| `~/.vmware-monitor/daemon.pid`, `~/.vmware-monitor/scan.log` (`notify.log_file` moves the log) | Scanner daemon | Only after `daemon start` |
| The file you name | `mcp-config generate --output <file>` | Only with `--output`; otherwise it prints |

Outbound traffic beyond vCenter/ESXi: the daemon posts to your Slack/Discord
webhook, only if you configured one and a scan finds an issue it sends — any
critical issue, or an alarm/event warning (host-log warnings and `info` rows
are never sent). If you configure `hyperarmor_consoles`, the optional HyperArmor
summary tool makes one HTTPS request to that Console's fixed
`/api/v1/deployment/summary` route; it never contacts vCenter or ESXi.

## Configuration

Start with one vCenter and a dedicated service account with the built-in **Read-Only** role on the intended inventory scope. Keep TLS verification enabled; trust your organization's CA before connecting.

```bash
# 1. Install the published package; no repository checkout is needed.
uv tool install vmware-monitor==2.6.5

# 2. Generate local config.yaml and .env through guided prompts.
vmware-monitor init

# 3. Check configuration, connectivity and authentication.
vmware-monitor doctor

# 4. Read the configured targets' health and attention summary.
vmware-monitor attention
```

`init` offers a connection test and asks before overwriting existing configuration. Use `init --skip-test` to write configuration without testing the connection yet. Password entry is hidden and the credential file is set to `0600`; keep it local. Installation does not start the optional daemon.

**First useful result:** verify the intended target and readable inventory/health facts in `attention`. Starting the CLI or passing `doctor` alone is not proof of a useful VMware query. Unreachable targets and unreadable objects are evidence gaps, not a healthy empty environment.

| Where you stopped | Next step |
|---|---|
| CLI not found | Check `uv tool dir --bin` and ensure the printed directory is on your shell's PATH. |
| Configuration missing | Run `vmware-monitor init`; a PyPI installation does not require copying templates from a checkout. |
| TLS or authentication fails | Trust the correct CA and check target/account details locally. Keep TLS verification enabled. |
| Authentication works but inventory is unreadable | Check the account's role and scope with the vCenter administrator; see [Least Privilege](#security). |
| A useful result is returned, or a step still blocks you | [Share setup progress](https://github.com/vmware-skills/marketplace/issues/new?template=setup-feedback.yml) using product/version and stage only. Keep target addresses, credentials and raw logs out of the public issue. |

For manual configuration, download the repository's [config.example.yaml](https://github.com/vmware-skills/VMware-Monitor/blob/main/config.example.yaml) and [.env.example](https://github.com/vmware-skills/VMware-Monitor/blob/main/.env.example), then save edited copies under `~/.vmware-monitor/` and set `.env` to `0600`. These source templates are an alternative to `init`, not files that a PyPI install places in your working directory.

### Declare `environment:` on each target

```yaml
targets:
  - name: prod-vcenter
    host: vcenter-prod.example.com
    environment: production   # production | staging | lab | <your own label>
```

`environment` is an optional label. This skill has zero write tools, so nothing
it exposes is ever gated by it — reads are never gated under any setting. It
matters for the write skills (`vmware-aiops`, `vmware-storage`, `vmware-nsx`)
pointed at the same vCenter: an environment-scoped `deny` rule in
`~/.vmware/rules.yaml` can match on the label to block their writes (e.g. freeze
`production`). A target with no label is simply not matched by such a rule.

### Choose the default target

```yaml
default_target: prod-vcenter   # optional; without it the first entry under targets: is used
```

A tool uses the default only when the request names no target. The MCP server
lists every configured target (name, type, host) in its instructions and asks the
agent to pick the one the question is about: a vCenter for the environment,
clusters or several hosts; the managing vCenter for a named ESXi host, since
vCenter holds that host's alarms, events and tasks; a standalone `esxi` target
only when asked about that host directly. When the request does not say which and
the answers would differ, the agent is told to ask. A result from a tool that takes
`target` carries `target: {name, type}` naming the target that answered, so the
answer can say where it came from; a request for a target name that is not
configured returns an error listing the configured names instead. A
`default_target` that names no configured target is an error, not a fallback —
falling back to the first entry is how a standalone ESXi host once answered a
question about vCenter.

### Optional HyperArmor Console (read-only)

`get_hyperarmor_deployment_summary` reads a stored deployment summary from one
explicitly named HyperArmor Console. It is independent of the vSphere targets:
it does not log in to vCenter or ESXi, and it accepts only one fixed route,
`GET /api/v1/deployment/summary`.

```yaml
hyperarmor_consoles:
  lab-console:                        # the --target / MCP target value
    url: https://hyperarmor.example    # https only; no path, query, fragment or credentials
    ca_file: /path/to/hyperarmor-ca.pem
    token_env: HYPERARMOR_LAB_TOKEN    # env var holding the bearer token
    environment: lab                   # policy environment for this alias
```

- The alias must not match a `targets:` name (case-insensitive). A collision is
  rejected before any request, so a console alias can never answer as a vCenter.
- `ca_file` must be an existing PEM file. TLS verification stays enabled, and the
  client ignores ambient proxy settings (`trust_env=False`) and refuses redirects.
- The bearer token is read at call time from the named environment variable. An
  empty value, or one containing CR/LF, is rejected. Keep the token out of
  `config.yaml`; use a 0600 `.env` or your secret manager.
- `environment` is the policy label for this alias. The alias is bound for the
  duration of the call, so policy and the config resolver agree even if
  `config.yaml` changes mid-call.
- Results are counts only. Per-console row names (`rows`) are dropped; the
  response is `{source, observedAt, summaryAgeSeconds, summaryFreshness: "unknown",
  summary}`.
- Errors are fixed codes, never upstream text: `AUTHORIZATION_DENIED`,
  `SERVICE_ERROR`, `INVALID_RESPONSE`, `RESPONSE_TOO_LARGE`, `TIMEOUT`, and
  `INVALID_CONFIGURATION` for a bad alias or config.
- The response body is capped at 1 MiB.
- **Verification limit**: this adapter has not been run against a real HyperArmor
  Console. Linux hosts, the stdio MCP transport, a real CA chain, and real
  Console responses are untested; treat a result as a local integration check,
  not production validation.

## Development Install

```bash
git clone --branch v2.6.5 https://github.com/vmware-skills/VMware-Monitor.git
cd VMware-Monitor
uv venv && source .venv/bin/activate
uv pip install -e .
```

## Usage Mode

Choose the best mode based on your AI tool:

| Platform | Recommended Mode | Why |
|----------|-----------------|-----|
| Claude Code, Cursor | **MCP** | Structured tool calls, no interactive confirmation needed, seamless experience |
| Aider, Codex, Gemini CLI, Continue | **CLI** | Lightweight, low context overhead, universal compatibility |
| Ollama + local models | **CLI** | Minimal context usage, works with any model size |

### Calling Priority

- **MCP-native tools** (Claude Code, Cursor): MCP first, CLI fallback
- **All other tools**: CLI first (MCP not needed)

> **Tip**: If your AI tool supports MCP, check whether `vmware-monitor` MCP server is loaded (`/mcp` in Claude Code). If not, configure it first — MCP provides the best hands-free experience.

## MCP Mode Configuration

For Claude Code / Cursor users who prefer structured tool calls, add to `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "vmware-monitor": {
      "command": "vmware-monitor",
      "args": ["mcp"],
      "env": {
        "VMWARE_MONITOR_CONFIG": "~/.vmware-monitor/config.yaml"
      }
    }
  }
}
```

> v1.5.15+ recommends the single-command form `vmware-monitor mcp`. Pre-1.5.15 used
> `uvx --from vmware-monitor==2.6.5 vmware-monitor-mcp`, which still works but re-resolves from
> PyPI on each launch and breaks behind corporate TLS proxies. The legacy
> `vmware-monitor-mcp` entry point is also kept for backward compatibility.

MCP exposes 36 read-only tools:

| Group | Tools |
|---|---|
| Inventory | `list_virtual_machines`, `list_esxi_hosts`, `list_all_datastores`, `list_all_clusters`, `list_all_networks`, `get_resource_pool_usage` |
| Health & triage | `get_alarms`, `get_events`, `get_cluster_health_summary`, `get_cross_vcenter_attention` |
| VM detail | `get_vm_info`, `list_vm_snapshots`, `get_vm_performance`, `find_aging_snapshots` |
| Host detail | `get_host_performance`, `scan_host_logs`, `get_host_sensors`, `get_host_services`, `get_ntp_status` |
| Platform state | `get_certificate_status`, `get_license_status`, `list_active_sessions`, `list_active_tasks`, `get_datastore_capacity` |
| Investigation bundles | `investigate_vm`, `investigate_host`, `investigate_datastore` |
| Patching & vSphere 9 | `get_cluster_patch_compliance`, `get_cluster_last_apply_result`, `get_host_memory_tiering`, `get_vcenter_deployment_size` |
| Backups | `get_vm_backup_snapshot_history` |
| Migration assessment | `get_migration_assessment`, `list_migration_candidates` |
| Account access | `get_access_info` |
| HyperArmor (optional) | `get_hyperarmor_deployment_summary` |

All accept an optional `target` parameter except `get_cross_vcenter_attention`, which
sweeps every configured target by design, and `get_hyperarmor_deployment_summary`,
which requires an explicit `hyperarmor_consoles` alias.

List-style tools take `limit` (default 50) to keep large inventories from flooding
context; `list_virtual_machines` additionally supports `sort_by`, `power_state`,
`fields`, and `folder_filter`.

Migration assessment reads only vSphere configuration and executes nothing. Its
`destination` option writes an offline HTML/CSV report; over a network MCP transport
that directory must be inside `VMWARE_MCP_FILE_ROOT`, and configuration/token
directories are always refused. Details: [`migration-assessment.md`](migration-assessment.md).

### Password obfuscation at rest

On first load, any plaintext `*_PASSWORD` value in `.env` is automatically
rewritten to a grep-safe `b64:<encoded>` form and decoded transparently at
runtime, so a casual `grep` of the file no longer reveals the password. Values
are read and written through python-dotenv's own parser, so the stored secret
never drifts from what you configured (quotes, inline comments, and trailing
whitespace are handled correctly).

> **This is obfuscation, not encryption.** Anyone who can read the file can
> still decode it. For real secrecy at rest, do not store the password in `.env`
> at all — inject it from a secret manager (HashiCorp Vault, CyberArk, AWS
> Secrets Manager, or a Kubernetes Secret) into the `*_PASSWORD` environment
> variable at process start. The code reads the env var either way.

## Serving MCP over HTTPS

By default the MCP server speaks stdio to one local client. To let clients on other machines reach it, serve it over
HTTPS. Every caller then needs a bearer token.

```bash
vmware-audit token create alice                      # prints the token once; give it to alice
vmware-monitor mcp --transport https --host 0.0.0.0 --port 8443 \
    --cert /etc/vmware-mcp/server.pem --key /etc/vmware-mcp/server-key.pem \
    --public-name mcp.example.com
```

- Clients connect to `https://mcp.example.com:8443/mcp` and send `Authorization: Bearer <token>`.
- `--public-name` lists every host name clients use (comma-separated); requests for any other Host or Origin are
  refused. Use a certificate your clients trust for those names.
- Behind a reverse proxy that terminates TLS (Nginx, HAProxy) on the same machine, use
  `--transport http --host 127.0.0.1 --public-name mcp.example.com` (the names the proxy forwards in `Host`), and
  have the proxy pass the `Authorization` header through.
- Behind a load balancer or gateway on another machine, keep `--transport https` (a self-signed certificate is
  fine: the balancer is the client that has to trust it), list in `--public-name` the host name the balancer sends
  as `Host`, and have it forward `Authorization`. Point its health probe at `GET /healthz`: it needs no token, returns
  only `{"status": "ok"}` and accepts any `Host` (vmware-policy ≥ 1.23.0). Every other path still needs the token.
- Correlation: each audit row stores the caller's `traceparent` trace-id, else its `X-Request-ID` /
  `X-Correlation-ID`. Have the agent platform send one, and `vmware-audit log --correlation-id ID` lists the calls
  behind one platform request.
- `vmware-audit token list` / `token revoke NAME` manage callers; a revoked token is refused from its next request.
  Replace a leaked token under a new name.
- The server will not start without at least one token, and checks before it binds that unauthenticated requests
  are refused.
- Each audit row records the caller as `token:<name>`. Calls run side by side, with up to `VMWARE_MCP_POOL_SIZE`
  (default 2) sessions per target; each session is a login on the target, and a call waits at most 300 s for one.
- **Everyone who can reach the endpoint acts with this server's account.** Tokens identify callers; they grant
  nothing on the platform. Run one endpoint per privilege level (for example a read-only account behind
  `--expose read`, and a separate endpoint for operators).
- **Several people or roles on one endpoint:** run `vmware-audit roles enable` once, then give each token a role (`vmware-audit token create NAME --role reader`, or a role in `roles.yaml` naming tools and targets; vmware-policy ≥ 1.24.0). A role limits what the token may call on this endpoint; it cannot grant more than the account has. See vmware-policy's README, "Roles for network callers".

## Behind an MCP gateway

A gateway (one MCP endpoint in front of several servers, for example vmware-monitor, vmware-aria and
vmware-log-insight) works with these servers as they are: each backend runs as in
[Serving MCP over HTTPS](#serving-mcp-over-https), and the gateway is just another client. Tool names do not
collide across vmware-monitor, vmware-aria and vmware-log-insight, so the gateway needs no prefixes. What to
decide:

- **Who the backend sees.** If the gateway calls every backend with one token of its own, every audit row says
  `token:<gateway>` and per-caller roles stop meaning anything. To keep per-person audit and roles, have the gateway
  **forward each caller's own `Authorization` header** to the backend. Servers on one host with the same `OPS_HOME`
  (default `~/.vmware`) share one token file, so one token per person works on all of them. A backend session is
  bound to the token that opened it, so the gateway must open a backend session per caller, not share one. If the gateway does
  its own authentication instead, give it a token per backend and accept that audit identifies the gateway, not
  the person; forward `traceparent` or `X-Request-ID` so `vmware-audit log --correlation-id ID` still ties calls to
  one platform request.
- **Read-only does not depend on the gateway.** Keep the layers on each backend: a read-only platform account (the
  real boundary), `--expose read` so write tools are never offered, and deny rules in `~/.vmware/rules.yaml`. A
  gateway misconfiguration then cannot turn into a write.
- **Tool list size is the main cost, not the extra hop.** The hop adds milliseconds; platform calls take hundreds
  of milliseconds to seconds. But clients put every offered tool's schema into the model's context on every turn.
  Even with `--expose read`, the schemas of vmware-monitor, vmware-aria and vmware-log-insight together come to
  about 30,000 tokens or more. Offer the gateway's clients a curated subset, or group
  tools per task, rather than passing all of them through.
- **Timeouts and sessions.** Set the gateway's per-call timeout above the longest call you expect: a call can wait
  up to 300 s for a free session to a busy target. A backend MCP session expires after 30 minutes idle; the gateway
  must start a new session when the backend answers 404 for an old one, as the MCP specification requires.
- **Scaling.** Run one backend endpoint per privilege level, not one per caller. Add sessions per target with
  `VMWARE_MCP_POOL_SIZE` before adding processes. Point the gateway's health checks at `GET /healthz`.

## Security

> **Disclaimer**: This is a community-maintained open-source project and is **not affiliated with, endorsed by, or sponsored by VMware, Inc. or Broadcom Inc.** "VMware" and "vSphere" are trademarks of Broadcom.

- **Read-Only toward vSphere**: This is an independent repository with zero destructive code paths. No power off, delete, create, reconfigure, or migrate functions exist in the codebase. Enforced by [`tests/eval/regression/test_read_only_enforcement.py`](https://github.com/vmware-skills/VMware-Monitor/blob/main/tests/eval/regression/test_read_only_enforcement.py) — in the source repository, not in this skill bundle — which allowlists every vSphere method the package calls against pyVmomi's own type metadata. It is a source-level check, not a runtime block; CI coverage does not enforce your live account's permissions. Use a least-privilege account (next item). Local files the skill writes are listed under [What "read-only" covers](#what-read-only-covers-and-what-it-writes-locally).
- **Least Privilege**: Give the skill a dedicated vCenter service account holding the built-in **Read-Only** role (propagated from the inventory root), not an administrator. That role has no privilege to change anything, so the read-only claim no longer rests on this code. Two reads need more than it grants: `list_active_sessions` reads the session list, which vCenter gates on `Sessions.TerminateSession` (a privilege that also allows ending sessions — without it the tool returns a one-row explanation instead); and ESXi host-log reads (`scan_host_logs` and the daemon's host-log pass) call `BrowseDiagnosticLog`, gated on `Global.Diagnostics`. Grant those only if you need those reads.
- **Source Code**: Fully open source at [github.com/vmware-skills/VMware-Monitor](https://github.com/vmware-skills/VMware-Monitor) (MIT). The `uv` installer fetches the `vmware-monitor` package from PyPI, which is built from this GitHub repository. We recommend reviewing the source code and commit history before deploying in production.
- **TLS Verification**: Enabled by default. Setting `verify_ssl: false` is solely for ESXi hosts using self-signed certificates in isolated lab/home environments. In production, always use CA-signed certificates with full TLS verification.
- **Credentials & Config**: This skill requires the following secrets, all stored in `~/.vmware-monitor/.env` (`chmod 600`, loaded via `python-dotenv`):
  - `VMWARE_<TARGET>_PASSWORD` — per-target password where `<TARGET>` is the uppercased target name from `config.yaml` (hyphens become underscores). Example: target named `vcenter-prod` uses `VMWARE_VCENTER_PROD_PASSWORD`.
  - (Optional) Webhook URLs for Slack/Discord notifications

  The config file `~/.vmware-monitor/config.yaml` stores only target hostnames, ports, and usernames — it does **not** contain passwords or tokens. The env var `VMWARE_MONITOR_CONFIG` points to this YAML file.
- **Webhook Data Scope**: Webhook notifications are **disabled by default**. When enabled, the daemon posts to **user-configured URLs only** (Slack, Discord, or any HTTP endpoint you control); no data is sent to any other service. Each payload carries critical/warning counts plus every critical issue and every alarm/event warning from that scan — host-log warnings go to `scan.log` only, and `info` rows (unreadable or partly-read host logs) are never sent. Each issue carries the entity name and one of: the alarm name, vCenter event message (sanitized, ≤500 chars), ESXi log line matching critical/panic/corrupt (sanitized, ≤200 chars), or a generic connection/policy failure class, without raw exception text. Event and log text can contain host names, IP addresses, and user names — treat the webhook destination as receiving operational data. No credentials from the skill's config or `.env` are included.
- **Prompt Injection Protection**: All vSphere-sourced content (event messages, host logs) is truncated, stripped of control characters, and wrapped in boundary markers (`[VSPHERE_EVENT]`/`[VSPHERE_HOST_LOG]`) before output to prevent prompt injection when consumed by LLM agents.

**The account is the boundary.** This skill has no write tools, but an agent that can run shell commands can reach
the platform without it (SSH, curl, govc, PowerCLI). Give the service account only the read privileges it needs;
nothing in the skill can stop the same credentials being used another way.

## Supported AI Platforms

| Platform | Status | Config File |
|----------|--------|-------------|
| Claude Code | Native Skill | `skills/vmware-monitor/SKILL.md` |
| Gemini CLI | Context file + MCP | `skills/vmware-monitor/SKILL.md` |
| OpenAI Codex CLI | Native skill | `skills/vmware-monitor/SKILL.md` |
| Aider | Conventions | `skills/vmware-monitor/SKILL.md` |
| Continue CLI | Rules | `skills/vmware-monitor/SKILL.md` |
| Trae IDE | Rules | `skills/vmware-monitor/SKILL.md` |
| Kimi Code CLI | Skill | `skills/vmware-monitor/SKILL.md` |
| MCP Server | MCP Protocol | `vmware_monitor/mcp_server/` |
| Python CLI | Standalone | N/A |

### MCP Server — Local Agent Compatibility

The MCP server works with any MCP-compatible agent via stdio transport. All 36 tools are **read-only**: 35 are vSphere reads, and one reads a fixed HyperArmor Console route without contacting vSphere. Config templates in `examples/mcp-configs/`:

| Agent | Local Models | Config Template |
|-------|:----------:|-----------------|
| Goose (Block) | Ollama, LM Studio | `goose.json` |
| LocalCowork (Liquid AI) | Fully offline | `localcowork.json` |
| mcp-agent (LastMile AI) | Ollama, vLLM | `mcp-agent.yaml` |
| VS Code Copilot | — | `vscode-copilot.json` |
| Cursor | — | `cursor.json` |
| Continue | Ollama | `continue.yaml` |
| Claude Code | — | `claude-code.json` |

```bash
# Example: Aider + Ollama (fully local, no cloud API)
aider --conventions skills/vmware-monitor/SKILL.md --model ollama/qwen2.5-coder:32b
```

## First Interaction: Environment Selection

When the user starts a conversation, **always ask first**:

1. **Which environment** do they want to monitor? (vCenter Server or standalone ESXi host)
2. **Which target** from their config? (e.g., `prod-vcenter`, `lab-esxi`)
3. If no config exists yet, guide them through creating `~/.vmware-monitor/config.yaml`

Daemon target reads (`daemon_scan`) and notification sends (`webhook_send`) pass Policy before network access. Their unified audit rows use `surface=daemon` and contain counts/outcomes, not endpoint URLs or incident text. Repeated unchanged failures are recorded once until recovery or an outcome change; successful operations are always recorded. A background scan with failed passes or unread/skipped log coverage is audited as incomplete.
