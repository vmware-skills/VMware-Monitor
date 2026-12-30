# Selected-object permissions and sourced exposure (candidate)

[中文](security-access-CN.md)

The additive candidate keeps `access-info` / `get_access_info` as root-folder
diagnostics. `security access` / `get_permission_exposure_report` instead read one
explicit vCenter entity and the **current authenticated query session**. The
candidate is not a published release; use the fixed source/wheel from its review.

```sh
# Obtain a real cluster MoID from the selected registered target first.
vmware-monitor inventory clusters --target vc91
vmware-monitor security access --target vc91 --entity-type ClusterComputeResource \
  --entity-id ACTUAL_CLUSTER_MOID --privilege System.View --format json
```

Replace ACTUAL_CLUSTER_MOID with that output's exact `moid`; do not use a display
name or guess an ID. Other accepted types: VirtualMachine, Folder, Datacenter,
ComputeResource, HostSystem, Datastore, ResourcePool, Network. IDs are scoped to the
selected vCenter's observed instance UUID. Optional `--expected-vcenter-uuid` and
`--expected-subject` reject mismatches before entity/privilege queries. Privileges
are explicit IDs (`--privilege` may repeat); omitted selection checks only System.View,
which establishes nothing about unqueried operations. Direct ESXi is unsupported
for these vCenter-only queries and yields unknown/error, without invoking them.

## How observations are bound

The collector reads currentSession, validates its key/user with SessionIsActive,
resolves the typed MoID with a read of the selected entity, and asks
HasPrivilegeOnEntities for exactly that entity/session/privilege set. It requires
one matching entity response, exactly one boolean for each privilege, then checks
that the current session/subject remains the same and active after that query.
`session.scope=effective_access_window` describes this interval; effective_access
records its own observation UTC.
Session keys and their hashes are never returned. The report records UTC and
session-proof scope, target/instance/entity/subject and the query source.
`binding.subject` is a sanitized, shortened display. Exact subject identity is
`binding.subject_identity`: scheme vcenter-uuid-userName-sha256-v1 hashes the
canonical vCenter UUID, a NUL separator and the complete current userName as UTF-8.
The identifier remains distinct when display text is shortened/redacted. It is a
point-in-time name binding, not an immutable directory ID or group-membership proof.

A valid complete false is `not_granted_on_entity`; expired/changed/mismatched
sessions and missing/duplicate/wrong-entity/non-boolean answers are unknown with
a fixed reason. A permission refusal stops the query path without credential
retry. SessionIsActive requires Sessions.ValidateSession: an account unable to
validate its session receives unknown/NoPermission; no additional privilege is
assigned by this feature. This is a point-in-time observation.

RetrieveEntityPermissions(inherited=True) and relevant role definitions are a
separate **caller-visible administrative lane**. Defining entity references,
propagation and group flags remain as returned, including complex-entity parent
references. Missing role/permission responses retain unknown coverage. Group
membership, nested IdP membership and estate-wide authority are not inferred.
Enumeration has a separate post-read session check. If enumeration is refused,
incomplete or its session changes, its lane becomes unknown and the entry returns
an error while retaining the earlier validated object facts and their timestamp.
No grant, role, session or identity-provider setting is modified.

Official contracts: [AuthorizationManager](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.AuthorizationManager.html)
and [SessionManager](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.SessionManager.html).

## Optional local endpoint evidence

`--exposure-file FILE` accepts a version-1 explicit local JSON file (regular UTF-8,
up to 1 MiB). No endpoint probe, discovery or firewall change occurs. The same
logical data may be passed as optional `exposure_evidence` to the MCP tool.
The source parameter/path is redacted in the audit trail; target, entity type/ID,
privilege selection and expected bindings remain subject to existing audit redaction.

```json
{
  "schema_version": 1,
  "endpoint_alias": "vc91",
  "observations": [{
    "source_id": "operator-export-1", "vantage_id": "admin-lan",
    "destination_alias": "vc91", "service": "vsphere-soap",
    "observed_at_utc": "2026-12-25T00:00:00Z",
    "reachable": true, "tls_verified": null, "path": "direct"
  }],
  "static_rules": [{
    "source_id": "firewall-export-1", "destination_alias": "vc91",
    "service": "vsphere-soap", "observed_at_utc": "2026-12-25T00:00:00Z",
    "decision": "unknown", "coverage": "selected_rule_only"
  }]
}
```

This is a **schema example**, not an actual network observation. All objects are
closed. Source/vantage/endpoint IDs are bounded identifiers, never URLs or secrets.
Observation services: vsphere-soap, mcp-http, mcp-https, management-https. Reachable
and tls_verified are boolean/null; path is direct/proxy/unknown. Static decision is
allow/deny/unknown; coverage is selected_rule_only or
provided_rule_set_unknown_completeness. Times need an explicit timezone. Every
row must match the declared endpoint alias. Duplicate source labels or two
vantage names do not attest independent networks. Output preserves per-row
reachability/TLS and rule assessment, with scope `provided_unverified_historical`,
independent-vantage verification and global exposure **unknown**. TLS failure does
not establish safe global unreachability. Missing data stays unknown.

## CLI / MCP / audit

CLI defaults to JSON; `--format text` shows the same safe facts/scope. A complete
object query exits 0 even when a queried privilege is not granted; unresolved or
invalid object/session evidence, or incomplete administrative enumeration, exits 2. Policy refusal uses the existing exit 1.
MCP uses the existing failed-frame contract (`isError` and shared error view) for
query errors, while an observed permission negative is a successful diagnostic
frame. One existing Policy/audit call covers each entry, before any connection;
there is no read/role/authorization bypass. Old root diagnosis remains separate.
IdP membership and missing restricted-account/TLS/network sources remain explicit
unknowns. Review records installation/source/dependency identities independently.

## Acceptance gaps and remote preparation

Use only already registered vc91 / vc8test configurations. An environment owner
must provide an existing valid account and exact entity references. Do not change
permissions to satisfy tests. Administrator current-session reads are useful
positive controls; restricted-account root/child override, real expiry, IdP-owned
membership, strict CA/SAN and negative TLS cases, server-side sources and independent
network vantages need their own prepared inputs. Local synthetic/SDK checks are
separate from those live gates. If a local profile lacks these target/credential
references, stop and run the fixed acceptance material on the configured test host.
Keep original CLI stdout/stderr, SDK frames, UTC/exit/identity and matched audit
rows in the reviewed sanitized return set; do not send credentials/config files.

An IdP import adapter awaits an actual authorized provider/export contract. This
slice retains unknown membership; independent network-source authentication is not implemented.
