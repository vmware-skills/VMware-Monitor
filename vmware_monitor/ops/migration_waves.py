"""Explainable migration waves from dependency components and readiness.

Connected components are atomic: every VM joined by an *applied* declarative
dependency (vApp or DRS affinity) lands in the same wave. Blocked components
come after unmeasured ones, which come after ready ones. A component larger
than the advisory maximum keeps its own wave and is called out — splitting it
would silently break the dependency the user asked to preserve.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from vmware_monitor.ops.migration_blockers import VmReadiness
from vmware_monitor.ops.migration_dependencies import DependencyGroup
from vmware_monitor.ops.migration_inventory import VmFacts

DEFAULT_MAX_VMS_PER_WAVE = 25


@dataclass(frozen=True)
class Wave:
    number: int
    members: tuple[str, ...]
    components: int
    ready: int
    unmeasured: int
    blocked: int
    attention: int
    rationale: str
    oversized: bool

    def to_dict(self) -> dict:
        return {
            "wave": self.number,
            "members": list(self.members),
            "vm_count": len(self.members),
            "components": self.components,
            "ready": self.ready,
            "unmeasured": self.unmeasured,
            "blocked": self.blocked,
            "attention": self.attention,
            "rationale": self.rationale,
            "oversized": self.oversized,
        }


@dataclass(frozen=True)
class WavePlan:
    waves: tuple[Wave, ...]
    components: tuple[tuple[str, ...], ...]
    notes: tuple[str, ...]
    oversized_components: tuple[tuple[str, ...], ...]


def build_components(
    vms: Iterable[VmFacts], groups: Iterable[DependencyGroup]
) -> list[tuple[str, ...]]:
    """Union VMs joined by applied, connecting groups; each VM otherwise alone."""
    moids = {vm.moid for vm in vms}
    parent: dict[str, str] = {moid: moid for moid in moids}

    def find(item: str) -> str:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(left: str, right: str) -> None:
        a, b = find(left), find(right)
        if a != b:
            parent[b] = a

    for group in groups:
        if not (group.connects and group.applied is True):
            continue
        members = [m for m in group.members if m in moids]
        for member in members[1:]:
            union(members[0], member)

    buckets: dict[str, list[str]] = {}
    for moid in moids:
        buckets.setdefault(find(moid), []).append(moid)
    return sorted(tuple(sorted(bucket)) for bucket in buckets.values())


def _classify(states: dict[str, VmReadiness], members: tuple[str, ...]) -> str:
    if any(states[m].readiness == "blocked" for m in members):
        return "blocked"
    if any(states[m].readiness == "unmeasured" for m in members):
        return "unmeasured"
    return "ready"


def build_waves(
    vms: Iterable[VmFacts],
    states: Iterable[VmReadiness],
    groups: Iterable[DependencyGroup],
    max_vms_per_wave: int = DEFAULT_MAX_VMS_PER_WAVE,
) -> WavePlan:
    """Order components into waves without ever splitting one."""
    if max_vms_per_wave < 1:
        raise ValueError("max_vms_per_wave must be at least 1.")
    facts = tuple(vms)
    state_map = {state.moid: state for state in states}
    missing = [vm.moid for vm in facts if vm.moid not in state_map]
    if missing:
        raise ValueError(
            "No readiness state for VM(s): "
            + ", ".join(sorted(missing))
            + ". Refusing to place a VM whose readiness was not measured."
        )

    components = build_components(facts, groups)
    ordered: list[tuple[tuple[str, ...], str]] = []
    for members in components:
        category = _classify(state_map, members)
        ordered.append((members, category))
    category_order = {"ready": 0, "unmeasured": 1, "blocked": 2}
    ordered.sort(
        key=lambda item: (
            category_order[item[1]],
            item[0][0].lower() if item[0] else "",
            len(item[0]),
        )
    )

    waves: list[Wave] = []
    notes: list[str] = []
    oversized: list[tuple[str, ...]] = []
    wave_number = 0

    for category in ("ready", "unmeasured", "blocked"):
        bucket = [members for members, cat in ordered if cat == category]
        if not bucket:
            continue
        current: list[tuple[str, ...]] = []
        current_size = 0

        def flush() -> None:
            nonlocal current, current_size, wave_number
            if not current:
                return
            wave_number += 1
            members = tuple(sorted(m for component in current for m in component))
            blocked = sum(1 for m in members if state_map[m].readiness == "blocked")
            unmeasured = sum(1 for m in members if state_map[m].readiness == "unmeasured")
            ready = sum(1 for m in members if state_map[m].readiness == "ready")
            attention = sum(1 for m in members if state_map[m].attention_findings)
            part = _rationale(category, len(current), blocked, unmeasured, ready)
            waves.append(
                Wave(
                    number=wave_number,
                    members=members,
                    components=len(current),
                    ready=ready,
                    unmeasured=unmeasured,
                    blocked=blocked,
                    attention=attention,
                    rationale=part,
                    oversized=any(len(c) > max_vms_per_wave for c in current),
                )
            )
            current = []
            current_size = 0

        for component in bucket:
            if len(component) > max_vms_per_wave:
                flush()
                oversized.append(component)
                notes.append(
                    f"Component of {len(component)} VMs exceeds the advisory maximum of "
                    f"{max_vms_per_wave} and was kept whole in its own wave."
                )
                current = [component]
                current_size = len(component)
                flush()
                continue
            if current and current_size + len(component) > max_vms_per_wave:
                flush()
            current.append(component)
            current_size += len(component)
        flush()

    if oversized:
        notes.append("Waves with oversized components are advisory, not a migration schedule.")
    return WavePlan(
        waves=tuple(waves),
        components=tuple(components),
        notes=tuple(notes),
        oversized_components=tuple(oversized),
    )


def _rationale(
    category: str, component_count: int, blocked: int, unmeasured: int, ready: int
) -> str:
    if category == "ready":
        return (
            f"{ready} ready VM(s) in {component_count} dependency component(s); "
            "no blocker observed."
        )
    if category == "unmeasured":
        return (
            f"{unmeasured} VM(s) with unread evidence in {component_count} component(s); "
            "confirm the missing fields before scheduling."
        )
    prefix = (
        f"{blocked} blocked VM(s) in {component_count} component(s); "
        "resolve blockers before migrating."
    )
    if unmeasured:
        prefix += f" {unmeasured} VM(s) in the same component also have unread evidence."
    return prefix
