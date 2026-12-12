# Migration Assessment (read-only, first version)

An evidence-first pre-migration view of VMs in a vSphere scope. This feature
**does not execute a migration** (no HCX, no conversion, no target write), does
not import another skill, and does not judge target-platform compatibility.

## What it answers

| Question | Evidence |
|---|---|
| What would move? | VM specs, guest OS, hardware version, storage committed/uncommitted, datastores and networks |
| What blocks a like-for-like move? | RDM, vGPU, DirectPath, Fault Tolerance, encrypted VM, multi-writer shared disk, USB passthrough, long snapshot chain |
| What could not be measured? | Unread required properties; DRS rules that could not be read; dependency groups cut by the scope |
| What must move together? | vApp membership and DRS VM-VM affinity rules (L1 declarative only) |
| What order? | Advisory waves built from dependency components, blocked last |

## Scope

`scope` is `all`, `cluster`, `folder` or `vapp`.

- `cluster`: the cluster name.
- `folder`: a folder path such as `/Colocation`; `--folder` accepts a substring.
- `vapp`: a vApp name or MoID.
- Tag-based scope is **not implemented** in this version: it would need Tagging
  REST endpoints that this repository has not verified. An unknown scope value
  is a teaching error, never a zero-VM answer.

An empty scope is reported as *checked and empty*, not as a failed read.

## Readiness is tri-state

| Value | Meaning |
|---|---|
| `blocked` | A blocking finding was observed |
| `unmeasured` | Some required evidence could not be read, or a dependency group is incomplete |
| `ready` | Every required field was read **and** no blocker was found |

`ready` is not a compatibility guarantee. In particular:

- guest OS support is **not** assessed — no authoritative local compatibility
  source is bundled, so it is never guessed;
- an old hardware version is **attention only** and does not change readiness,
  because target support is unknown here;
- usage gaps (CPU, memory or storage counters unread) weaken sizing but do not
  by themselves block a migration.

The property distinction is deliberate: `vim.VirtualMachine.snapshot` is
optional, so an absent `snapshot` key means "no snapshots" and is a checked
zero. A returned `SnapshotInfo` whose root list cannot be read makes the VM
`unmeasured`. Required collections such as `config.hardware.device` stay
`unmeasured` when absent.

**Known assumption**: the shared `_collect` helper builds its result from the
PropertyCollector `propSet` only and ignores `missingSet`. Under a restricted
account, a denied `snapshot` read and a VM with no snapshots can both surface
as an absent key, so the checked-zero reading above is an explicit assumption
in that case. Its behaviour under a restricted account has not been verified
on real hardware.

## Blockers

| Kind | Trigger |
|---|---|
| `rdm` | Raw device mapping disk |
| `vgpu` | Virtual GPU device |
| `direct_path` | DirectPath I/O device |
| `fault_tolerance` | FT state other than `notConfigured`; an unrecognised state is unmeasured |
| `encrypted_vm` | VM encryption configured |
| `multi_writer` | Disk with `sharingMultiWriter` |
| `usb_passthrough` | USB passthrough device |
| `snapshot_chain` | At least 10 snapshots, or snapshot depth at least 3 |

Counts in `summary.blocker_counts` count **unique VMs per blocker kind**, not
devices, so two RDMs on one VM count as one blocked VM.

## Dependencies

Every edge is `L1_declarative` — configuration, not observed traffic.

| Source | Effect |
|---|---|
| vApp membership | Connects members into one component |
| DRS VM-VM affinity, enabled | Connects members |
| DRS VM-VM anti-affinity | Reported, but does **not** merge members |
| DRS VM-host rule | Reported, but creates no VM-to-VM edge. Its VM members are resolved from the `VmGroup` named by `vmGroupName`; a rule whose group cannot be resolved is a `drs_rule_members_unresolved` gap, never a silent skip |
| Disabled or unread `enabled` | Reported, not applied to the wave graph |

Gaps that make VMs `unmeasured` rather than "independent":

- DRS rules could not be read (`drs_rules_unreadable`) — dependencies are
  unknown, not absent;
- a rule names VMs outside the scope (`dependency_crosses_scope`);
- an unclassified rule type (`drs_rule_type_unknown`);
- a VM-host rule's VM group could not be resolved
  (`drs_rule_members_unresolved`) — membership is unknown, not empty.

`l2_network_traffic` is **always** present: no packet-level or flow evidence is
read, so a clean dependency graph is never proof of independence.

## Waves

Dependency components are atomic — a vApp or an applied affinity rule is never
split across waves. Waves are packed in this order:

1. components whose members are all `ready`;
2. components containing an `unmeasured` member (with no blocked member);
3. components containing a `blocked` member.

A component larger than `max_vms_per_wave` (default 25) keeps its own wave and
is flagged `oversized`; splitting it would break the dependency the user asked
to preserve. Waves are advisory, not a migration schedule.

## Output

The default MCP/CLI result is a summary: readiness counts, blocker/attention
counts, wave table, coverage gaps and method notes. `include_details` (CLI
`--details`) adds top-N envelopes for VM rows, blocker findings and
dependency groups (`limit`/`truncated`; raise the limit to see more).

`list_migration_candidates` returns the family list envelope
`{items, returned, limit, total, truncated, hint}` with rows ordered blocked →
unmeasured → ready, plus name and readiness filters.

This is a **top-N page, not offset paging**: when `truncated` is true, raise
`limit` or narrow with `name_filter`/`readiness`/`scope` to see the rest. There
is no `offset` parameter, and the envelope never claims a page beyond the
requested `limit`.

## Report files

`destination` (CLI `--destination`) writes a self-contained report directory:

- `migration-assessment-<stamp>.html` — offline HTML, no scripts or external
  assets, every vSphere value HTML-escaped;
- `migration-vms-...csv`, `migration-blockers-...csv`,
  `migration-dependencies-...csv`, `migration-waves-...csv`,
  `migration-coverage-gaps-...csv`.

CSV keeps `unmeasured` rows and the coverage-gap file, so a reader cannot
mistake "not measured" for "clean". Cells that begin with `=`, `+`, `-`, `@`,
tab or carriage return are prefixed with an apostrophe to stop spreadsheet
formula execution.

The directory goes through the family host-path check. Over a network MCP
transport it must be inside `VMWARE_MCP_FILE_ROOT`; the server's configuration
and token directories are always refused. The default is no file at all.

**Read-only scope**: read-only refers to vSphere — no vSphere object is ever
modified or migrated. Writing these local report files when `destination` is
set is a deliberate, explicit, opt-in host side effect; omit `destination` and
the tool writes nothing.

## Limits in this first version

- No L2 traffic observation; no NSX/AVI/Aria/VKS evidence (those are explicit
  gaps and the companion skills must be called separately).
- No target-platform profile, no guest-OS support matrix, no Aria rightsizing.
- No tag scope, no migration execution, no scheduled waves.
- Not exercised against real vCenter/ESXi hardware in this change; all tests
  use synthetic pyVmomi properties. In particular, whether a restricted
  account's denied optional-property read is distinguishable from an absent
  key is unverified because `missingSet` is ignored.
