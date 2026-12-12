<!-- mcp-name: io.github.vmware-skills/vmware-monitor -->

# VMware-Monitor

VM investigation keeps its event timeline scoped to the selected VM. Related host, cluster and datastore state and alarms remain context; investigate those objects separately for their event history.

<a id="readme-overview"></a>

Find what needs attention across VMware infrastructure, with evidence.

English · [简体中文](https://github.com/vmware-skills/VMware-Monitor/blob/main/README-CN.md)

Community-maintained · MIT · Not an official VMware/Broadcom product.

[![24-second illustrative investigation demo](https://raw.githubusercontent.com/vmware-skills/marketplace/main/assets/demos/vmware-skills-en.gif)](https://github.com/vmware-skills/marketplace/releases/download/demos-2026-11-13-operations/vmware-skills-en.mp4)

Synthetic-data GIF; video includes redacted historical screenshots. [Download the AI-narrated family introduction (~3 min)](https://github.com/vmware-skills/marketplace/releases/download/demos-2026-11-13-operations/vmware-skills-en.mp4)

<a id="readme-capabilities-and-workflows"></a>

## Why use it?

- Summarize cluster and cross-vCenter priorities.
- Correlate VM, host, datastore and event observations.
- Keep unreadable objects and missing evidence visible.
- Assess pre-migration readiness, declarative dependencies and advisory waves without executing a migration.

<a id="readme-quick-start"></a>

## Get started

Get one useful read-only result from one vCenter:

```sh
uv tool install vmware-monitor==2.6.6
vmware-monitor init
vmware-monitor doctor
vmware-monitor attention
```

Requires uv and Python >=3.10. `init` prompts for your target and credentials locally, writes the configuration, and offers a connection test. Use a dedicated account with the vCenter **Read-Only** role; keep TLS verification enabled and trust your organization's CA. Existing configuration is kept unless you choose to overwrite it.

After `doctor` passes, check that `attention` returns readable facts for the intended target. An unreachable target or missing permissions is a setup blocker, not a healthy result. [Setup and troubleshooting](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md#configuration).

One-click installs, after `init`: [Claude Desktop extension (.mcpb)](https://github.com/vmware-skills/VMware-Monitor/releases/download/v2.6.6/vmware-monitor-2.6.6.mcpb) · [Install in VS Code](https://insiders.vscode.dev/redirect/mcp/install?name=vmware-monitor&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22vmware-monitor%3D%3D2.6.6%22%2C%22vmware-monitor-mcp%22%5D%7D). Both run the same pinned 2.6.6 server and read the configuration `init` wrote.

For agent-host installation, use the [setup guide](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md) and [Cursor, Codex, Gemini CLI, Cline and local-model examples](https://github.com/vmware-skills/marketplace/blob/main/docs/agent-hosts.md).

Choose a model with the [shared model-fit workflow](https://github.com/vmware-skills/marketplace/blob/main/model-fit/RUNNER.md): compare the same tasks, review quality and safety, then select the smallest tested passing configuration per task group; this is not a production guarantee.

<a id="readme-safety-and-audit"></a>

## Know the boundaries

No VMware infrastructure mutation tools. Local configuration, audit logs and reports still write files; optional daemon and webhook behavior is documented separately.

<a id="readme-mcp-configuration"></a> <a id="readme-troubleshooting"></a> <a id="readme-reference"></a>

## Go deeper

- [Capabilities](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/capabilities.md)
- [CLI reference](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/cli-reference.md)
- [Agent guardrails](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/agent-guardrails.md)
- [Detailed usage and architecture](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/detailed-guide.md)
- [MCP launch configuration](https://github.com/vmware-skills/VMware-Monitor/blob/main/.mcp.json)
- [Canonical skill instructions](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/SKILL.md)

<a id="readme-companion-skills"></a>

Part of [VMware Skills](https://github.com/vmware-skills/marketplace): 15 skills, 14 MCP servers and one shared Policy library. If it helps your work, star the family portal.

<a id="readme-license"></a>

[Share setup progress or a first result](https://github.com/vmware-skills/marketplace/issues/new?template=setup-feedback.yml) · [Using it at your organization?](https://github.com/orgs/vmware-skills/discussions/71) · [Report a bug](https://github.com/vmware-skills/VMware-Monitor/issues) · [MIT](https://github.com/vmware-skills/VMware-Monitor/blob/main/LICENSE)

## Patch report evidence

The existing vLCM compliance and last-apply reports include `patch_evidence` in MCP responses. It is `unknown`: the documented payload does not prove that a patch has reached the active process. The current CLI does not display this field. A vLCM HTTP 503 remains unavailable rather than a successful result. These reports do not establish mitigation, patch completion or vulnerability status; real vCenter behavior has not been validated in this release.

Events now show the affected object. Successful DRS migrations are informational. Provisioned overcommit remains capacity context; only actual datastore usage >=90% triggers the local capacity heuristic (not a vCenter alarm). Growth rates require historical evidence and are not inferred from a snapshot.
