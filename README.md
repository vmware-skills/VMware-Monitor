<!-- mcp-name: io.github.vmware-skills/vmware-monitor -->

MCP onboarding: [positioning, connections, safety and audit](https://github.com/vmware-skills/marketplace/blob/main/docs/mcp-guide.md).

# VMware-Monitor

<!-- weekly-highlights:2026-12-07:start -->
## This week — 7–13 December 2026

Based on main and published releases at the time of this update.

- Released 2.7.0: read-only migration assessment with readiness, dependencies and waves; explicit snapshot read failures remain unmeasured, and zero-host patch compliance is unknown.
- Added a read-only HyperArmor deployment summary (37 MCP tools total). Fleet counts are context, not proof of asset protection.
- The earlier 2.6.5 release attributes health events to objects, treats successful DRS migrations as informational, and stops warning on thin provisioning alone. Real 8.0.3 migration checks covered 14 VMs; destination compatibility and seven coverage gaps remain explicit.

See [release notes](RELEASE_NOTES.md) for details.
<!-- weekly-highlights:2026-12-07:end -->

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
- Read a stored HyperArmor deployment summary from one configured Console over a fixed read-only route, without contacting vSphere (not validated against a real Console in this repository).

<a id="readme-quick-start"></a>

## Get started

Get one useful read-only result from one vCenter:

```sh
uv tool install vmware-monitor==2.7.0
vmware-monitor init
vmware-monitor doctor
vmware-monitor attention
```

Requires uv and Python >=3.10. `init` prompts for your target and credentials locally, writes the configuration, and offers a connection test. Use a dedicated account with the vCenter **Read-Only** role; keep TLS verification enabled and trust your organization's CA. Existing configuration is kept unless you choose to overwrite it.

After `doctor` passes, check that `attention` returns readable facts for the intended target. An unreachable target or missing permissions is a setup blocker, not a healthy result. [Setup and troubleshooting](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md#configuration).

One-click installs, after `init`: [Claude Desktop extension (.mcpb)](https://github.com/vmware-skills/VMware-Monitor/releases/download/v2.7.0/vmware-monitor-2.7.0.mcpb) · [Install in VS Code](https://insiders.vscode.dev/redirect/mcp/install?name=vmware-monitor&config=%7B%22type%22%3A%22stdio%22%2C%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22vmware-monitor%3D%3D2.7.0%22%2C%22vmware-monitor-mcp%22%5D%7D). Both run the same pinned 2.7.0 server and read the configuration `init` wrote.

For agent-host installation, use the [setup guide](https://github.com/vmware-skills/VMware-Monitor/blob/main/skills/vmware-monitor/references/setup-guide.md) and [Cursor, Codex, Gemini CLI, Cline and local-model examples](https://github.com/vmware-skills/marketplace/blob/main/docs/agent-hosts.md).

Choose a model with the [shared model-fit workflow](https://github.com/vmware-skills/marketplace/blob/main/model-fit/RUNNER.md): compare the same tasks, review quality and safety, then select the smallest tested passing configuration per task group; this is not a production guarantee.

<a id="readme-safety-and-audit"></a>

## Know the boundaries

No VMware infrastructure mutation tools. Local configuration, audit logs and reports still write files; optional daemon and webhook behavior is documented separately. The optional HyperArmor Console summary makes one fixed HTTPS request and never calls vCenter or ESXi.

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

## Local security-posture candidate (SP-1/2/3)

Unreleased local candidate, not a runtime or complete vulnerability-coverage result. The shipped VMSA catalog remains checked as of 2026-10-19; no new official response matrices were verified and no fixes were invented. KEV/CVSS enrichment never advances that date. Reports keep historical matcher evidence and separately mark current exposure unknown across an unverified interval or failed source. Coverage lists describe catalog entries/branches, not all advisories or estate coverage; unknown denominators are null.

Harden's additive `security_posture` separates exposure, mitigation, patch and baseline. `list_violations` accepts summary/standard/full depth; every projection retains states, dates, source health and gaps. CLI JSON/text/CSV carry catalog limitations; existing historical evidence is preserved. Production report readers do not supply verified control/process evidence, so mitigation/patch remain unknown. Only explicitly verified internal evidence may classify an independent fact; task success, configured mode, a build string or baseline pass never establishes a running fix.

Monitor reuses existing compliance/last-apply reads and bounded nested base_image/components. Its additive patch_evidence is unknown because these contracts do not prove active-process completion. No new vSphere endpoint, refresh/check or write path is enabled. The separate HyperArmor deployment-summary adapter (SP-4) is present in this repository build; it calls one fixed Console route and has not been validated against a real Console. An applied-but-old-process condition is pending only with explicit applied and residual-process/restart evidence; otherwise unknown.

Unreadable enrichment cache or a recorded failed enrichment update keeps prior catalog/cache data and exposes failure health. A failed update records only local non-secret status; it does not replace the old cache or perform another request. No automatic VMSA publishing pipeline is provided. Real host/permissions/data flow/LivePatch validation remains NOT_TESTED; offline tests are separate evidence. No installation, credentials, backend/model call, patch/reboot, push or release is authorized by this candidate.

Events now show the affected object. Successful DRS migrations are informational. Provisioned overcommit remains capacity context; only actual datastore usage >=90% triggers the local capacity heuristic (not a vCenter alarm). Growth rates require historical evidence and are not inferred from a snapshot.

Testing: [local tests and validation boundaries](TESTING.md).

## Typed event evidence

[Typed event evidence](skills/vmware-monitor/references/event-evidence.md).

[Local deployment report (candidate)](docs/deployment-check.md) — explicit local manifest and optional startup evidence.

[Selected-object security report (candidate)](docs/security-access.md)
