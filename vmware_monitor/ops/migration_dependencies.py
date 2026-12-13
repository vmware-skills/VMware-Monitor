"""L1 (declarative) dependency evidence for migration waves.

Every edge here is derived from *configuration*, not observed traffic:

* a vApp groups its members;
* a DRS VM-VM affinity rule connects its members;
* an anti-affinity rule is reported but does **not** connect them;
* a disabled rule is reported but is not applied.

No L2 traffic source is read (that would require NSX Intelligence, owned by
another skill). The result always carries that gap, so a clean dependency graph
is never presented as proof that VMs are independent.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pyVmomi import vim

from vmware_monitor.ops._collect import _collect
from vmware_monitor.ops.migration_inventory import CoverageGap, VmFacts

if TYPE_CHECKING:
    from pyVmomi.vim import ServiceInstance

EVIDENCE_LEVEL = "L1_declarative"
L2_GAP_KIND = "l2_network_traffic"


@dataclass(frozen=True)
class DependencyGroup:
    kind: str
    name: str
    evidence_level: str
    members: tuple[str, ...]
    connects: bool
    applied: bool | None
    note: str

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "name": self.name,
            "evidence_level": self.evidence_level,
            "members": list(self.members),
            "connects": self.connects,
            "applied": self.applied,
            "note": self.note,
        }


class RuleGroups(tuple):
    """Rule-derived groups, plus the gaps that made some rules inconclusive.

    A tuple subclass so callers can index/iterate it like the other group
    collections while still reading ``unmeasured_vms`` and ``gaps``.
    """

    def __new__(cls, groups=(), unmeasured_vms=(), gaps=()):
        obj = super().__new__(cls, tuple(groups))
        obj.unmeasured_vms = tuple(sorted(set(unmeasured_vms)))
        obj.gaps = tuple(gaps)
        return obj


@dataclass(frozen=True)
class DependencyResult:
    groups: tuple[DependencyGroup, ...]
    gaps: tuple[CoverageGap, ...]
    unmeasured_vms: tuple[str, ...]


def build_vapp_groups(vms: Iterable[VmFacts]) -> list[DependencyGroup]:
    """One group per vApp: a vApp is a migration unit even with one VM."""
    by_app: dict[str, list[VmFacts]] = {}
    for vm in vms:
        if vm.parent_vapp_moid:
            by_app.setdefault(vm.parent_vapp_moid, []).append(vm)
    groups = []
    for app_moid, members in sorted(by_app.items()):
        app_name = next((m.parent_vapp_name for m in members if m.parent_vapp_name), app_moid)
        groups.append(
            DependencyGroup(
                kind="vapp",
                name=app_name,
                evidence_level=EVIDENCE_LEVEL,
                members=tuple(sorted(m.moid for m in members)),
                connects=True,
                applied=True,
                note="VM members of the same vApp.",
            )
        )
    return groups


def _rule_members(rule) -> list:
    return list(getattr(rule, "vm", None) or [])


def _entry_members(entry: dict) -> list:
    """Members for a rule entry, preferring members resolved by the collector.

    ``vim.cluster.VmHostRuleInfo`` has no ``vm`` attribute; its members are the
    VMs of the VmGroup named by ``vmGroupName``. The collector resolves that
    group and stores the result on the entry.
    """
    if "members" in entry:
        return list(entry.get("members") or [])
    return _rule_members(entry.get("rule"))


def _vm_groups(config) -> dict[str, list]:
    """Map VmGroup names to member refs from the runtime ConfigInfoEx.

    ``configurationEx`` is declared as ``vim.ComputeResource.ConfigInfo``, so
    only the runtime object (``vim.cluster.ConfigInfoEx``) carries ``group``.
    """
    groups: dict[str, list] = {}
    for group in getattr(config, "group", None) or []:
        if isinstance(group, vim.cluster.VmGroup):
            name = getattr(group, "name", "") or ""
            groups[name] = list(getattr(group, "vm", None) or [])
    return groups


def _rule_entry(cluster: str, rule, vm_groups: dict[str, list]) -> dict:
    """Build one rule entry, resolving VM-host rule members through its group.

    A rule whose VM group cannot be resolved keeps ``members_unresolved`` so
    ``build_rule_groups`` can report a gap; dropping it silently would make a
    dependency look absent when it is only unknown.
    """
    entry = {"cluster": cluster, "rule": rule}
    if isinstance(rule, vim.cluster.VmHostRuleInfo):
        group_name = getattr(rule, "vmGroupName", None)
        if group_name and group_name in vm_groups:
            entry["members"] = vm_groups[group_name]
        else:
            entry["members_unresolved"] = True
    return entry


def _rule_kind(rule) -> str | None:
    if isinstance(rule, vim.cluster.AffinityRuleSpec):
        return "drs_affinity"
    if isinstance(rule, vim.cluster.AntiAffinityRuleSpec):
        return "drs_anti_affinity"
    if isinstance(rule, vim.cluster.VmHostRuleInfo):
        return "drs_vm_host"
    return None


def build_rule_groups(vms: Iterable[VmFacts], rules: Iterable[dict]) -> RuleGroups:
    """Convert DRS rules into groups; never turn "unread" into "unrelated".

    ``rules`` is a sequence of ``{"cluster": name, "rule": rule_object}``.
    A rule that names VMs outside the assessment scope is recorded as a gap and
    its in-scope members become unmeasured: their connected component is not
    fully inside the scope.
    """
    scoped = {vm.moid for vm in vms}
    groups: list[DependencyGroup] = []
    gaps: list[CoverageGap] = []
    unmeasured: list[str] = []

    for entry in rules:
        cluster = entry.get("cluster") or ""
        rule = entry.get("rule")
        kind = _rule_kind(rule)
        if entry.get("members_unresolved"):
            gaps.append(
                CoverageGap(
                    "drs_rule_members_unresolved",
                    f"DRS rule {getattr(rule, 'name', '<unnamed>')!r} on "
                    f"{cluster or 'an unnamed cluster'} references a VM group that could "
                    "not be resolved; its VM membership is unknown, not empty.",
                    None,
                )
            )
            continue
        members_in = [str(getattr(ref, "_moId", "") or "") for ref in _entry_members(entry)]
        members_in = [m for m in members_in if m in scoped]
        if not members_in:
            continue

        if kind is None:
            gaps.append(
                CoverageGap(
                    "drs_rule_type_unknown",
                    f"DRS rule {getattr(rule, 'name', '<unnamed>')!r} on "
                    f"{cluster or 'an unnamed cluster'} has a type this feature does not "
                    "classify; its dependency is unknown.",
                    len(members_in),
                )
            )
            unmeasured.extend(members_in)
            continue

        enabled = getattr(rule, "enabled", None)
        applied = True if enabled is True else False if enabled is False else None
        all_members = [str(getattr(ref, "_moId", "") or "") for ref in _entry_members(entry)]
        outside = [m for m in all_members if m not in scoped]
        if outside:
            gaps.append(
                CoverageGap(
                    "dependency_crosses_scope",
                    f"DRS rule {getattr(rule, 'name', '<unnamed>')!r} includes "
                    f"{len(outside)} VM(s) outside the assessed scope; its group is incomplete.",
                    len(members_in),
                )
            )
            unmeasured.extend(members_in)

        if kind == "drs_anti_affinity":
            connects = False
            note = (
                "Anti-affinity keeps VMs apart; it is reported but does not merge them "
                "into one wave."
            )
        elif kind == "drs_vm_host":
            connects = False
            note = "VM-host placement rule; it does not create a VM-to-VM dependency edge."
        else:
            connects = applied is True
            note = "Affinity rule groups these VMs."

        if applied is False:
            note += " The rule is disabled, so it is not applied."
        elif applied is None:
            note += " Its enabled state could not be read, so it is not applied in the wave graph."
            gaps.append(CoverageGap(
                "drs_rule_state_unknown",
                f"DRS rule {getattr(rule, 'name', '<unnamed>')!r} has an unknown enabled state.",
                len(members_in),
            ))
            unmeasured.extend(members_in)

        if len(members_in) >= 2 or kind == "drs_vm_host":
            groups.append(
                DependencyGroup(
                    kind=kind,
                    name=getattr(rule, "name", "") or "<unnamed>",
                    evidence_level=EVIDENCE_LEVEL,
                    members=tuple(sorted(members_in)),
                    connects=connects,
                    applied=applied,
                    note=note,
                )
            )

    return RuleGroups(groups, unmeasured_vms=unmeasured, gaps=gaps)


def collect_dependency_groups(si: ServiceInstance, vms: Iterable[VmFacts]) -> DependencyResult:
    """Read DRS rules once; a failure leaves every VM unmeasured, never "no rules"."""
    facts = tuple(vms)
    groups = list(build_vapp_groups(facts))
    gaps: list[CoverageGap] = []
    unmeasured: list[str] = []

    try:
        # Request the whole property. ``configurationEx`` is declared as
        # ``vim.ComputeResource.ConfigInfo``; ``rule``/``group`` exist only on
        # the runtime ``vim.cluster.ConfigInfoEx``. A subpath request such as
        # ``configurationEx.rule`` is rejected by real vCenter 8.0.3 with
        # ``vmodl.query.InvalidProperty``.
        clusters = _collect(si, [vim.ClusterComputeResource], ["name", "configurationEx"])
    except Exception as exc:
        gaps.append(
            CoverageGap(
                "drs_rules_unreadable",
                f"DRS rules could not be read ({type(exc).__name__}); "
                "declarative dependencies are unknown, not absent.",
                len(facts),
            )
        )
        unmeasured.extend(vm.moid for vm in facts)
        clusters = []

    rules = []
    for _cluster, props in clusters:
        cluster = props.get("name") or ""
        config = props.get("configurationEx")
        if config is None:
            affected = [
                vm.moid
                for vm in facts
                if not cluster or not vm.cluster or vm.cluster == cluster
            ]
            if affected:
                gaps.append(CoverageGap(
                    "drs_rules_unreadable",
                    f"DRS rules for {cluster or 'an unnamed cluster'} were not returned.",
                    len(affected),
                ))
                unmeasured.extend(affected)
            continue
        # The whole object was read: an absent ``rule`` means no rules (a
        # checked zero), not an unread property.
        vm_groups = _vm_groups(config)
        rules.extend(
            _rule_entry(cluster, rule, vm_groups)
            for rule in (getattr(config, "rule", None) or [])
        )
    rule_groups = build_rule_groups(facts, rules)
    groups.extend(rule_groups)
    gaps.extend(rule_groups.gaps)
    unmeasured.extend(rule_groups.unmeasured_vms)

    gaps.append(
        CoverageGap(
            L2_GAP_KIND,
            "No L2 traffic was observed: vmware-monitor reads configuration only. "
            "Dependencies may be incomplete; use an NSX traffic source for observed edges.",
            len(facts),
        )
    )

    return DependencyResult(
        groups=tuple(groups),
        gaps=tuple(gaps),
        unmeasured_vms=tuple(sorted(set(unmeasured))),
    )
