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
vmware-monitor scan now | scan logs [--host <name>] | daemon start|stop|status | doctor [--skip-auth]
```

> Full CLI reference (all flags + activity/tasks/sessions): see `references/cli-reference.md`


## Setup

```bash
uv tool install vmware-monitor==2.7.0
vmware-monitor init      # guided: prompts for host/user/password, writes config + .env (chmod 600), then verifies
```

`init` stores the password grep-safe (obfuscated `b64:`, never plaintext) and
locks `.env` to 0600. Prefer it over hand-editing; manual steps:
`references/setup-guide.md`.

> Full setup guide, security details, and AI platform compatibility: see `references/setup-guide.md`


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
