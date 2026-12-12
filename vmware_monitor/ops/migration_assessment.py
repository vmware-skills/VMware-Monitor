"""Orchestration for the read-only migration assessment.

The assessment composes four evidence modules and adds the two things a user
needs before trusting a result:

* global coverage gaps (what this feature deliberately did not read), and
* a short method note that says the assessment is configuration-only, does not
  execute a migration, and does not import any other skill.

Readiness is per VM: ``blocked`` > ``unmeasured`` > ``ready``. A dependency gap
that makes the component incomplete lifts a ``ready`` VM to ``unmeasured``; it
never clears a ``blocked`` one.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime, timezone

from vmware_policy import paginated

from vmware_monitor.ops.migration_blockers import VmReadiness, evaluate_blockers
from vmware_monitor.ops.migration_dependencies import (
    DependencyResult,
    collect_dependency_groups,
)
from vmware_monitor.ops.migration_inventory import (
    SCOPES,
    CoverageGap,
    ScopeError,
    VmFacts,
    collect_vm_facts,
)
from vmware_monitor.ops.migration_report import write_report_files
from vmware_monitor.ops.migration_waves import DEFAULT_MAX_VMS_PER_WAVE, build_waves

READINESS_VALUES = ("ready", "unmeasured", "blocked")
#: Candidate rows surface the worst evidence first, matching the docs.
READINESS_RANK = {"blocked": 0, "unmeasured": 1, "ready": 2}
DEFAULT_DETAIL_LIMIT = 50

_METHOD_NOTES = (
    "Read-only assessment: no migration is executed (no HCX, no conversion, no target write).",
    "Dependency evidence is L1 declarative only: vApp membership and DRS VM-VM rules. "
    "No L2 traffic was observed, so dependencies may be incomplete.",
    "vmware-monitor does not import other skills. NSX security groups/DFW, AVI pools, Aria "
    "rightsizing and VKS namespace dependencies are unmeasured; call those skills separately.",
    "Guest OS support and target platform compatibility are not judged; no local authoritative "
    "compatibility source is bundled. A VM marked ready is not a compatibility guarantee.",
    "Waves are advisory and keep dependency components atomic. Blocked components are placed "
    "after ready and unmeasured ones, never mixed into them.",
    "Unmeasured fields are not a clean result; they mean the evidence could not be read.",
)


def _vm_rows(states: Iterable[VmReadiness], facts: Iterable[VmFacts] | None = None) -> list[dict]:
    """Flatten readiness (and, when available, inventory facts) into report rows."""
    fact_map = {f.moid: f for f in facts} if facts is not None else {}
    rows = []
    for state in states:
        fact = fact_map.get(state.moid)
        rows.append(
            {
                "moid": state.moid,
                "name": state.name,
                "readiness": state.readiness,
                "cluster": fact.cluster if fact else None,
                "host": fact.host if fact else None,
                "power_state": fact.power_state if fact else None,
                "cpus": fact.cpus if fact else None,
                "memory_mb": fact.memory_mb if fact else None,
                "guest_os": fact.guest_os if fact else None,
                "hardware_version": fact.hardware_version if fact else None,
                "storage_committed_bytes": fact.storage_committed_bytes if fact else None,
                "storage_uncommitted_bytes": fact.storage_uncommitted_bytes if fact else None,
                "datastores": list(fact.datastores) if fact else [],
                "networks": list(fact.networks) if fact else [],
                "snapshot_count": fact.snapshot_count if fact else None,
                "blocker_kinds": [f.kind for f in state.blocking_findings],
                "attention_kinds": [f.kind for f in state.attention_findings],
                "unmeasured_fields": list(state.unmeasured_fields),
                "usage_gaps": list(state.usage_gaps),
            }
        )
    return rows


def apply_dependency_evidence(
    states: Iterable[VmReadiness], dependencies: DependencyResult
) -> tuple[VmReadiness, ...]:
    """Lift ready VMs whose component is incomplete; leave blocked VMs blocked."""
    affected = set(dependencies.unmeasured_vms)
    out = []
    for state in states:
        if state.moid not in affected:
            out.append(state)
            continue
        fields = tuple(sorted(set(state.unmeasured_fields) | {"dependencies"}))
        readiness = state.readiness if state.readiness == "blocked" else "unmeasured"
        out.append(replace(state, readiness=readiness, unmeasured_fields=fields))
    return tuple(out)


def _policy_gaps(inventory, dependencies: DependencyResult, total_vms: int) -> list[CoverageGap]:
    guest_os = sum(1 for vm in inventory.vms if vm.guest_os)
    return [
        CoverageGap(
            "unsupported_guest_os",
            "Guest OS support is not assessed: this feature bundles no authoritative local "
            "compatibility data, so it does not guess. Check the target platform's guest OS "
            "support matrix separately.",
            guest_os or None,
        ),
        CoverageGap(
            "nsx_security_dependency",
            "NSX security groups and DFW rules were not read. VMs sharing an NSX security "
            "construct may have a dependency this assessment does not see. "
            "Use vmware-nsx-security.",
            total_vms,
        ),
        CoverageGap(
            "avi_dependency",
            "AVI (NSX ALB) pools and virtual services were not read. Load-balancer membership "
            "may add a dependency this assessment does not see. Use vmware-avi.",
            total_vms,
        ),
        CoverageGap(
            "vks_namespace_dependency",
            "VKS Supervisor namespaces and TKC clusters were not read. Workloads in a namespace "
            "may depend on each other beyond vSphere configuration. Use vmware-vks.",
            total_vms,
        ),
        CoverageGap(
            "aria_rightsizing",
            "Aria historical metrics and rightsizing were not read. Sizing uses real-time "
            "vSphere counters only; Aria is the better source for target sizing.",
            total_vms,
        ),
        CoverageGap(
            "target_platform_profile",
            "No target platform profile is part of this first version. Compatibility, sizing and "
            "blocker severity per target are not judged.",
            total_vms,
        ),
    ]


def _validate(
    scope: str, scope_value: str | None, limit: int | None, wave_limit: int, max_vms_per_wave: int
) -> None:
    if scope not in SCOPES:
        raise ScopeError(f"Unknown scope {scope!r}. Use one of: {', '.join(SCOPES)}.")
    if scope != "all" and not (scope_value or "").strip():
        raise ScopeError(f"scope_value is required when scope={scope!r}.")
    if scope == "all" and (scope_value or "").strip():
        raise ScopeError("scope_value is not used with scope='all'.")
    if limit is not None and limit < 1:
        raise ValueError(f"limit must be at least 1 (got {limit}). Omit limit for the default.")
    if wave_limit < 1:
        raise ValueError(f"wave_limit must be at least 1 (got {wave_limit}).")
    if max_vms_per_wave < 1:
        raise ValueError(f"max_vms_per_wave must be at least 1 (got {max_vms_per_wave}).")


def _scope_dict(inventory) -> dict:
    return {
        "kind": inventory.scope_kind,
        "value": inventory.scope_value,
        "resolved": inventory.scope_resolved,
        "note": inventory.note,
    }


def _details(rows: list[dict], findings, groups, limit: int | None) -> tuple[dict, dict, dict]:
    effective = DEFAULT_DETAIL_LIMIT if limit is None else limit
    vm_page = paginated(rows[:effective], limit=effective, total=len(rows))
    finding_rows = [f.to_dict() for f in findings]
    finding_page = paginated(finding_rows[:effective], limit=effective, total=len(finding_rows))
    group_rows = [g.to_dict() for g in groups]
    group_page = paginated(group_rows[:effective], limit=effective, total=len(group_rows))
    return vm_page, finding_page, group_page


def _build(
    si,
    target_name: str,
    scope: str,
    scope_value: str | None,
    limit: int | None,
    wave_limit: int,
    max_vms_per_wave: int,
) -> tuple[dict, dict, list[dict]]:
    inventory = collect_vm_facts(si, scope=scope, scope_value=scope_value)
    blocker_report = evaluate_blockers(inventory.vms)
    dependencies = collect_dependency_groups(si, inventory.vms)
    states = apply_dependency_evidence(blocker_report.states, dependencies)
    plan = build_waves(
        inventory.vms, states, dependencies.groups, max_vms_per_wave=max_vms_per_wave
    )

    gaps = (
        list(inventory.coverage_gaps)
        + list(dependencies.gaps)
        + _policy_gaps(inventory, dependencies, len(inventory.vms))
    )
    if "l2_network_traffic" not in {gap.kind for gap in gaps}:
        # The dependency module always emits this, but the orchestrator must not
        # depend on a callee for the one gap that keeps a clean graph honest.
        gaps.append(
            CoverageGap(
                "l2_network_traffic",
                "No L2 traffic was observed: dependencies are declarative only "
                "and may be incomplete.",
                len(inventory.vms),
            )
        )
    summary = {
        "vms_total": len(inventory.vms),
        "ready": sum(1 for s in states if s.readiness == "ready"),
        "blocked": sum(1 for s in states if s.readiness == "blocked"),
        "unmeasured": sum(1 for s in states if s.readiness == "unmeasured"),
        "attention": sum(1 for s in states if s.attention_findings),
        "blocker_counts": blocker_report.blocker_counts,
        "attention_counts": blocker_report.attention_counts,
        "dependency_groups": len(dependencies.groups),
        "wave_count": len(plan.waves),
        "waves": len(plan.waves),
        "coverage_gaps": len(gaps),
    }

    vm_rows = _vm_rows(states, inventory.vms)
    detail, findings_page, groups_page = _details(
        vm_rows, blocker_report.findings, dependencies.groups, limit
    )

    waves_page = paginated(
        [w.to_dict() for w in plan.waves[:wave_limit]],
        limit=wave_limit,
        total=len(plan.waves),
    )
    full_waves = paginated([w.to_dict() for w in plan.waves], limit=None, total=len(plan.waves))

    assessment = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target": target_name,
        "scope": _scope_dict(inventory),
        "summary": summary,
        "waves": waves_page,
        "coverage_gaps": [gap.to_dict() for gap in gaps],
        "notes": list(_METHOD_NOTES),
        "waves_note": list(plan.notes),
        "details_included": True,
        "vms": detail,
        "blocker_findings": findings_page,
        "dependencies": groups_page,
    }
    report_assessment = {
        **assessment,
        "waves": full_waves,
        "vms": paginated(vm_rows, limit=None, total=len(vm_rows)),
        "blocker_findings": paginated(
            [f.to_dict() for f in blocker_report.findings],
            limit=None,
            total=len(blocker_report.findings),
        ),
        "dependencies": paginated(
            [g.to_dict() for g in dependencies.groups],
            limit=None,
            total=len(dependencies.groups),
        ),
        "details_included": True,
    }
    return assessment, report_assessment, vm_rows


def get_migration_assessment(
    si,
    target_name: str,
    scope: str = "all",
    scope_value: str | None = None,
    include_details: bool = False,
    limit: int | None = None,
    wave_limit: int = 10,
    max_vms_per_wave: int = DEFAULT_MAX_VMS_PER_WAVE,
    destination: str | None = None,
) -> dict:
    """Return a migration assessment summary; details and files only on request.

    Default output is summary + counts + waves + coverage gaps. ``include_details``
    adds paginated VM, blocker and dependency envelopes. ``destination`` writes an
    offline HTML + CSV report to a host directory and returns its paths.
    """
    _validate(scope, scope_value, limit, wave_limit, max_vms_per_wave)
    assessment, report_assessment, _rows = _build(
        si, target_name, scope, scope_value, limit, wave_limit, max_vms_per_wave
    )

    if include_details:
        response = dict(assessment)
    else:
        response = {
            **assessment,
            "details_included": False,
            "vms": None,
            "blocker_findings": None,
            "dependencies": None,
        }

    if destination:
        response["report"] = write_report_files(report_assessment, destination)
    return response


def list_migration_candidates(
    si,
    target_name: str,
    scope: str = "all",
    scope_value: str | None = None,
    name_filter: str | None = None,
    readiness: str | None = None,
    limit: int = 50,
) -> dict:
    """Paginated per-VM readiness rows, ordered blocked → unmeasured → ready."""
    if limit < 1:
        raise ValueError(f"limit must be at least 1 (got {limit}).")
    if readiness is not None and readiness not in READINESS_VALUES:
        raise ValueError(
            f"readiness must be one of {', '.join(READINESS_VALUES)} (got {readiness!r})."
        )
    _validate(scope, scope_value, None, 1, 1)

    inventory = collect_vm_facts(si, scope=scope, scope_value=scope_value)
    blocker_report = evaluate_blockers(inventory.vms)
    dependencies = collect_dependency_groups(si, inventory.vms)
    states = apply_dependency_evidence(blocker_report.states, dependencies)

    rows = _vm_rows(states, inventory.vms)
    counts = {
        value: sum(1 for row in rows if row["readiness"] == value) for value in READINESS_VALUES
    }

    if name_filter:
        needle = name_filter.strip().lower()
        rows = [row for row in rows if needle in (row["name"] or "").lower()]
    if readiness:
        rows = [row for row in rows if row["readiness"] == readiness]

    rows.sort(
        key=lambda row: (READINESS_RANK[row["readiness"]], (row["name"] or "").lower(), row["moid"])
    )
    return paginated(
        rows[:limit],
        limit=limit,
        total=len(rows),
        target=target_name,
        scope={"kind": inventory.scope_kind, "value": inventory.scope_value},
        counts=counts,
    )
