"""Per-VM migration readiness from vSphere-native evidence only.

Three outcomes, and only three:

* ``blocked`` — a blocking finding was observed (RDM, vGPU, DirectPath, FT,
  encrypted VM, multi-writer disk, USB passthrough, long snapshot chain);
* ``unmeasured`` — some evidence needed to rule those out could not be read;
* ``ready`` — every required field was read and no blocker was found.

``ready`` therefore means "no blocker found in what could be read", not a
migration guarantee. Attention-only findings (an old hardware version) never
change readiness: the target platform's support is unknown to this feature.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from vmware_monitor.ops.migration_inventory import VmFacts

#: Device kinds that block a like-for-like migration.
_DEVICE_KINDS = ("rdm", "vgpu", "direct_path", "multi_writer", "usb_passthrough")
_EXPECTED_DEVICE_KINDS = frozenset(_DEVICE_KINDS)

#: vSphere FaultToleranceState values. ``notConfigured`` is the safe one.
_FT_NOT_CONFIGURED = "notConfigured"
_FT_CONFIGURED_STATES = frozenset(
    {"enabled", "disabled", "needSecondary", "starting", "running", "stopping", "error"}
)

#: Thresholds are advisory, deliberately conservative, and visible in output.
SNAPSHOT_COUNT_BLOCKER = 10
SNAPSHOT_DEPTH_BLOCKER = 3
OLD_HARDWARE_VERSION = 13  # vmx-13 / ESXi 6.0 era; target support is unmeasured

BLOCKING = "blocking"
ATTENTION = "attention"


@dataclass(frozen=True)
class BlockerFinding:
    moid: str
    vm_name: str
    kind: str
    severity: str
    detail: str

    def to_dict(self) -> dict:
        return {
            "moid": self.moid,
            "vm_name": self.vm_name,
            "kind": self.kind,
            "severity": self.severity,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class VmReadiness:
    moid: str
    name: str
    readiness: str
    blocking_findings: tuple[BlockerFinding, ...]
    attention_findings: tuple[BlockerFinding, ...]
    unmeasured_fields: tuple[str, ...]
    usage_gaps: tuple[str, ...]

    def to_dict(self) -> dict:
        return {
            "moid": self.moid,
            "name": self.name,
            "readiness": self.readiness,
            "blocker_kinds": [f.kind for f in self.blocking_findings],
            "attention_kinds": [f.kind for f in self.attention_findings],
            "unmeasured_fields": list(self.unmeasured_fields),
            "usage_gaps": list(self.usage_gaps),
        }


@dataclass(frozen=True)
class BlockerReport:
    states: tuple[VmReadiness, ...]
    findings: tuple[BlockerFinding, ...]
    blocker_counts: dict
    attention_counts: dict
    summary: dict


def _finding(vm: VmFacts, kind: str, severity: str, detail: str) -> BlockerFinding:
    return BlockerFinding(vm.moid, vm.name, kind, severity, detail)


def _device_findings(vm: VmFacts) -> list[BlockerFinding]:
    findings = []
    for device in vm.devices:
        # An unknown device kind is ignored on purpose: this first version lists
        # what it knows. It does not turn an unknown device into a blocker.
        if device.kind in _EXPECTED_DEVICE_KINDS:
            findings.append(_finding(vm, device.kind, BLOCKING, f"{device.label}: {device.detail}"))
    return findings


def _snapshot_findings(vm: VmFacts) -> list[BlockerFinding]:
    if vm.snapshot_count is None or vm.snapshot_depth is None:
        return []
    findings = []
    if vm.snapshot_count >= SNAPSHOT_COUNT_BLOCKER:
        findings.append(
            _finding(
                vm,
                "snapshot_chain",
                BLOCKING,
                f"{vm.snapshot_count} snapshots (threshold {SNAPSHOT_COUNT_BLOCKER})",
            )
        )
    elif vm.snapshot_depth >= SNAPSHOT_DEPTH_BLOCKER:
        findings.append(
            _finding(
                vm,
                "snapshot_chain",
                BLOCKING,
                f"snapshot depth {vm.snapshot_depth} (threshold {SNAPSHOT_DEPTH_BLOCKER})",
            )
        )
    return findings


def evaluate_blockers(vms: Iterable[VmFacts]) -> BlockerReport:
    """Evaluate every VM, keeping observed, unread, and attention-only apart."""
    states: list[VmReadiness] = []
    all_findings: list[BlockerFinding] = []

    for vm in vms:
        blocking: list[BlockerFinding] = []
        attention: list[BlockerFinding] = []
        unmeasured = list(vm.incomplete_fields)

        blocking.extend(_device_findings(vm))
        blocking.extend(_snapshot_findings(vm))

        if vm.ft_state == _FT_NOT_CONFIGURED:
            pass
        elif vm.ft_state in _FT_CONFIGURED_STATES:
            blocking.append(
                _finding(vm, "fault_tolerance", BLOCKING, f"Fault Tolerance state: {vm.ft_state}")
            )
        else:
            if "ft_state" not in unmeasured:
                unmeasured.append("ft_state")

        if vm.encrypted is True:
            blocking.append(_finding(vm, "encrypted_vm", BLOCKING, "VM encryption is configured"))
        elif vm.encrypted is None and "encryption" not in unmeasured:
            unmeasured.append("encryption")

        if vm.hardware_version is not None and vm.hardware_version_number is None:
            if "hardware_version" not in unmeasured:
                unmeasured.append("hardware_version")
        elif (
            vm.hardware_version_number is not None
            and vm.hardware_version_number < OLD_HARDWARE_VERSION
        ):
            attention.append(
                _finding(
                    vm,
                    "old_hardware_version",
                    ATTENTION,
                    f"{vm.hardware_version}; this version predates vmx-{OLD_HARDWARE_VERSION}. "
                    "Target platform support is not assessed by this feature.",
                )
            )

        if blocking:
            readiness = "blocked"
        elif unmeasured:
            readiness = "unmeasured"
        else:
            readiness = "ready"

        state = VmReadiness(
            moid=vm.moid,
            name=vm.name,
            readiness=readiness,
            blocking_findings=tuple(blocking),
            attention_findings=tuple(attention),
            unmeasured_fields=tuple(sorted(set(unmeasured))),
            usage_gaps=vm.usage_gaps,
        )
        states.append(state)
        all_findings.extend(blocking)
        all_findings.extend(attention)

    blocker_moids: dict[str, set[str]] = {}
    attention_moids: dict[str, set[str]] = {}
    for state in states:
        for finding in state.blocking_findings:
            blocker_moids.setdefault(finding.kind, set()).add(finding.moid)
        for finding in state.attention_findings:
            attention_moids.setdefault(finding.kind, set()).add(finding.moid)
    blocker_counts = {kind: len(moids) for kind, moids in sorted(blocker_moids.items())}
    attention_counts = {kind: len(moids) for kind, moids in sorted(attention_moids.items())}

    states.sort(key=lambda s: (s.name.lower(), s.moid))
    all_findings.sort(key=lambda f: (f.moid, f.severity, f.kind))
    summary = {
        "vms_total": len(states),
        "ready": sum(1 for s in states if s.readiness == "ready"),
        "blocked": sum(1 for s in states if s.readiness == "blocked"),
        "unmeasured": sum(1 for s in states if s.readiness == "unmeasured"),
        "attention": sum(1 for s in states if s.attention_findings),
        "blocker_counts": dict(sorted(blocker_counts.items())),
        "attention_counts": dict(sorted(attention_counts.items())),
    }
    return BlockerReport(
        states=tuple(states),
        findings=tuple(all_findings),
        blocker_counts=dict(sorted(blocker_counts.items())),
        attention_counts=dict(sorted(attention_counts.items())),
        summary=summary,
    )
