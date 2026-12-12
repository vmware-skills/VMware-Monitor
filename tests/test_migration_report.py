"""Report safety, cross-skill isolation and live-registry checks.

Split from ``test_migration_assessment.py`` to keep each test module focused:
this one covers the file output (unmeasured rows, escaping, protected
destinations), the no-other-skill boundary and the MCP/access registration.
"""

from __future__ import annotations

import ast
import asyncio
from datetime import datetime, timezone
from pathlib import Path

import pytest
from pyVmomi import vim

from vmware_monitor.ops import (
    migration_assessment,
    migration_blockers,
    migration_inventory,
    migration_report,
    migration_waves,
)

HOST = vim.HostSystem("host-1")


def _fact(name: str, *, moid: str, config: bool = True) -> migration_inventory.VmFacts:
    """Minimal synthetic VM; no config means the VM must be unmeasured."""
    props: dict = {
        "name": name,
        "runtime.powerState": "poweredOn",
        "runtime.faultToleranceState": "notConfigured",
        "runtime.host": HOST,
        "datastore": [],
        "network": [],
        "snapshot": None,
        "_moid": moid,
    }
    if config:
        cfg = vim.vm.ConfigInfo()
        cfg.version = "vmx-21"
        props.update(
            {
                "config": cfg,
                "config.version": "vmx-21",
                "config.hardware.numCPU": 4,
                "config.hardware.memoryMB": 8192,
                "config.guestFullName": "Ubuntu 24.04",
                "config.template": False,
                "config.hardware.device": [],
                "summary.storage.committed": 1_000_000,
                "summary.storage.uncommitted": 200_000,
                "summary.quickStats.overallCpuUsage": 100,
                "summary.quickStats.guestMemoryUsage": 2048,
            }
        )
    ctx = migration_inventory.InventoryContext(
        host_names={HOST: "esx-1"},
        host_clusters={HOST: "cluster-a"},
        datastore_names={},
        network_names={},
        folder_map={},
        vapp_names={},
        cluster_names=("cluster-a",),
    )
    return migration_inventory.build_vm_facts(vim.VirtualMachine(moid), props, ctx)


def _inventory(*vms: migration_inventory.VmFacts) -> migration_inventory.InventoryResult:
    return migration_inventory.InventoryResult(
        vms=tuple(vms),
        scope_kind="all",
        scope_value=None,
        scope_resolved=True,
        note="scope ok",
        coverage_gaps=(),
    )


def _report_assessment() -> dict:
    vm_ready = _fact("web-1", moid="vm-1")
    vm_unknown = _fact("db-1", moid="vm-2", config=False)
    vm_formula = _fact("=cmd|calc", moid="vm-3")
    vm_xss = _fact("<script>alert(1)</script>", moid="vm-4")
    inventory = _inventory(vm_ready, vm_unknown, vm_formula, vm_xss)
    states = migration_blockers.evaluate_blockers(inventory.vms)
    plan = migration_waves.build_waves(inventory.vms, states.states, (), max_vms_per_wave=10)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target": "vc-1",
        "scope": {"kind": "all", "value": None, "resolved": True, "note": "scope ok"},
        "summary": {
            "vms_total": 4,
            "ready": 3,
            "blocked": 0,
            "unmeasured": 1,
            "attention": 0,
            "blocker_counts": {},
            "attention_counts": {},
            "dependency_groups": 0,
            "wave_count": len(plan.waves),
            "coverage_gaps": 1,
        },
        "waves": {
            "items": [
                {
                    "wave": w.number,
                    "members": list(w.members),
                    "vm_count": len(w.members),
                    "components": w.components,
                    "ready": w.ready,
                    "unmeasured": w.unmeasured,
                    "blocked": w.blocked,
                    "attention": w.attention,
                    "rationale": w.rationale,
                    "oversized": w.oversized,
                }
                for w in plan.waves
            ],
            "returned": len(plan.waves),
            "limit": 10,
            "total": len(plan.waves),
            "truncated": False,
            "hint": None,
        },
        "vms": {
            "items": migration_assessment._vm_rows(states.states),
            "returned": 4,
            "limit": 50,
            "total": 4,
            "truncated": False,
            "hint": None,
        },
        "blocker_findings": {
            "items": [],
            "returned": 0,
            "limit": 50,
            "total": 0,
            "truncated": False,
            "hint": None,
        },
        "dependencies": {
            "items": [],
            "returned": 0,
            "limit": 50,
            "total": 0,
            "truncated": False,
            "hint": None,
        },
        "coverage_gaps": [
            {"kind": "l2_network_traffic", "message": "No L2 traffic was observed.", "affected": 4}
        ],
        "notes": ["No migration execution."],
        "details_included": True,
    }


@pytest.mark.unit
def test_csv_keeps_unmeasured_rows_and_escapes_formula_cells(tmp_path):
    assessment = _report_assessment()
    result = migration_report.write_report_files(assessment, str(tmp_path / "out"))

    vms_csv = Path(result["files"]["vms"]).read_text(encoding="utf-8")
    assert "unmeasured" in vms_csv
    assert "'=cmd|calc" in vms_csv
    gaps_csv = Path(result["files"]["coverage_gaps"]).read_text(encoding="utf-8")
    assert "l2_network_traffic" in gaps_csv


@pytest.mark.unit
def test_html_escapes_every_vsphere_value():
    assessment = _report_assessment()
    html = migration_report.render_html(assessment)
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html


@pytest.mark.unit
def test_report_destination_cannot_be_the_control_directory():
    assessment = _report_assessment()
    with pytest.raises(ValueError, match="configuration"):
        migration_report.write_report_files(assessment, "~/.vmware")


@pytest.mark.unit
def test_migration_modules_do_not_import_another_skill():
    ops = Path(__file__).resolve().parents[1] / "vmware_monitor" / "ops"
    forbidden = {
        "vmware_aiops",
        "vmware_storage",
        "vmware_vks",
        "vmware_nsx",
        "vmware_nsx_security",
        "vmware_aria",
        "vmware_avi",
        "vmware_harden",
        "vmware_vdi",
        "vmware_privateai",
        "vmware_pilot",
        "vmware_debug",
        "vmware_log_insight",
    }
    offenders = []
    for path in sorted(ops.glob("migration_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            for name in names:
                if name.split(".")[0] in forbidden:
                    offenders.append(f"{path.name}:{node.lineno} imports {name}")
    assert not offenders, offenders


@pytest.mark.unit
def test_new_tools_are_registered_read_only_and_in_the_access_table():
    from vmware_monitor.access_requirements import REQUIREMENTS
    from vmware_monitor.mcp_server.server import mcp

    tools = {t.name: t for t in asyncio.run(mcp.list_tools())}
    for name in ("get_migration_assessment", "list_migration_candidates"):
        assert name in tools, f"{name} is not registered"
        assert tools[name].annotations.readOnlyHint is True
        assert tools[name].description.startswith("[READ]")
        assert name in REQUIREMENTS
