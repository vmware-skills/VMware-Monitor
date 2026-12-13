"""Unit tests for the read-only migration assessment first version.

Synthetic pyVmomi objects only: no live vCenter, no real inventory. The point is
to pin the *honesty* rules as hard as the feature:

* a field that could not be read becomes ``unmeasured``, never "healthy";
* an unreadable DRS-rule set never reads as "no dependencies";
* an empty scope is a checked empty, not a failure and not a green verdict;
* no L2 traffic is available, and the result says so;
* nothing in this feature imports another skill.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from pyVmomi import vim, vmodl

from vmware_monitor.ops import (
    migration_assessment,
    migration_blockers,
    migration_dependencies,
    migration_inventory,
    migration_waves,
)

VM_TYPE = vim.VirtualMachine
HOST_TYPE = vim.HostSystem
CLUSTER_TYPE = vim.ClusterComputeResource
DATASTORE_TYPE = vim.Datastore
NETWORK_TYPE = vim.Network


# ---------------------------------------------------------------------------
# Synthetic vSphere objects
# ---------------------------------------------------------------------------


def _ctx(**overrides) -> migration_inventory.InventoryContext:
    host = vim.HostSystem("host-1")
    base = dict(
        host_names={host: "esx-1"},
        host_clusters={host: "cluster-a"},
        datastore_names={vim.Datastore("datastore-1"): "ds-1"},
        network_names={vim.Network("network-1"): "net-1"},
        folder_map={},
        vapp_names={},
        cluster_names=("cluster-a",),
    )
    base.update(overrides)
    return migration_inventory.InventoryContext(**base)


def _vm_props(
    name: str,
    *,
    moid: str = "vm-1",
    config: bool = True,
    version: str = "vmx-21",
    cpus: int = 4,
    memory_mb: int = 8192,
    guest_os: str = "Ubuntu 24.04",
    devices=None,
    devices_key: bool = True,
    host: bool = True,
    ft: str | None = "notConfigured",
    ft_key: bool = True,
    snapshot=None,
    snapshot_key: bool = True,
    datastores_key: bool = True,
    datastores=None,
    networks_key: bool = True,
    networks=None,
    usage: bool = True,
    key_id=None,
    parent_vapp=None,
    template: bool = False,
) -> dict:
    """Build the flattened property dict ``_collect`` returns for one VM."""
    host_ref = vim.HostSystem("host-1")
    ds_ref = vim.Datastore("datastore-1")
    net_ref = vim.Network("network-1")
    props: dict = {
        "name": name,
        "runtime.powerState": "poweredOn",
        "datastore": [ds_ref] if datastores is None else datastores,
        "network": [net_ref] if networks is None else networks,
    }
    if config:
        cfg = vim.vm.ConfigInfo()
        cfg.version = version
        props["config"] = cfg
        props["config.version"] = version
        props["config.hardware.numCPU"] = cpus
        props["config.hardware.memoryMB"] = memory_mb
        props["config.guestFullName"] = guest_os
        props["config.template"] = template
        if key_id is not None:
            props["config.keyId"] = key_id
        if devices_key:
            props["config.hardware.device"] = [] if devices is None else devices
    if host:
        props["runtime.host"] = host_ref
    if ft_key:
        props["runtime.faultToleranceState"] = ft
    if snapshot_key:
        props["snapshot"] = snapshot
    if not datastores_key:
        props.pop("datastore")
    if not networks_key:
        props.pop("network")
    if parent_vapp is not None:
        props["parentVApp"] = parent_vapp
    if usage:
        props["summary.storage.committed"] = 1_000_000
        props["summary.storage.uncommitted"] = 200_000
        props["summary.quickStats.overallCpuUsage"] = 100
        props["summary.quickStats.guestMemoryUsage"] = 2048
    props["_moid"] = moid
    return props


def _vm(moid: str) -> vim.VirtualMachine:
    return vim.VirtualMachine(moid)


def _facts(name: str, *, moid: str = "vm-1", **kwargs) -> migration_inventory.VmFacts:
    return migration_inventory.build_vm_facts(
        _vm(moid), _vm_props(name, moid=moid, **kwargs), _ctx()
    )


def _snapshot_tree(name: str, children=(), age_days: float = 1.0) -> vim.vm.SnapshotTree:
    tree = vim.vm.SnapshotTree()
    tree.name = name
    tree.createTime = datetime.now(timezone.utc) - timedelta(days=age_days)
    tree.childSnapshotList = list(children)
    return tree


def _snapshot_chain(depth: int, *, age_days: float = 1.0) -> vim.vm.SnapshotInfo:
    child = None
    for level in reversed(range(depth)):
        tree = _snapshot_tree(f"snap-{level}", [child] if child else [], age_days + level)
        child = tree
    info = vim.vm.SnapshotInfo()
    info.rootSnapshotList = [child] if child else []
    info.currentSnapshot = None
    return info


def _flat_disk(sharing: str | None = None) -> vim.vm.device.VirtualDisk:
    disk = vim.vm.device.VirtualDisk()
    disk.key = 2000
    backing = vim.vm.device.VirtualDisk.FlatVer2BackingInfo()
    if sharing is not None:
        backing.sharing = sharing
    disk.backing = backing
    return disk


def _rdm_disk() -> vim.vm.device.VirtualDisk:
    disk = vim.vm.device.VirtualDisk()
    disk.key = 2001
    disk.backing = vim.vm.device.VirtualDisk.RawDiskMappingVer1BackingInfo()
    return disk


def _vgpu() -> vim.vm.device.VirtualPCIPassthrough:
    device = vim.vm.device.VirtualPCIPassthrough()
    device.key = 3000
    device.backing = vim.vm.device.VirtualPCIPassthrough.VmiopBackingInfo()
    device.backing.vgpu = "grid_a100-10c"
    return device


def _directpath() -> vim.vm.device.VirtualPCIPassthrough:
    device = vim.vm.device.VirtualPCIPassthrough()
    device.key = 3001
    device.backing = vim.vm.device.VirtualPCIPassthrough.DeviceBackingInfo()
    device.backing.deviceName = "0000:3b:00.0"
    return device


def _usb() -> vim.vm.device.VirtualUSB:
    device = vim.vm.device.VirtualUSB()
    device.key = 4000
    return device


def _rejecting_collector(entries):
    """Fake ``_collect`` that rejects base-typed property subpaths.

    Real vCenter 8.0.3 refuses ``configurationEx.rule`` because the declared
    property type is ``vim.ComputeResource.ConfigInfo``; only the runtime
    ``vim.cluster.ConfigInfoEx`` carries ``rule``/``group``. A request for the
    whole ``configurationEx`` resolves, a request for a subpath raises
    ``vmodl.query.InvalidProperty``. ``entries`` are the real
    ``(managed_object, props)`` pairs ``_collect`` returns, holding runtime
    ``ConfigInfoEx`` objects, so the test exercises the parsing path, not just
    a dict shape.
    """
    requested: list[tuple[str, ...]] = []

    def fake_collect(si, obj_type, paths):
        requested.append(tuple(paths))
        for path in paths:
            if path.startswith("configurationEx."):
                raise vmodl.query.InvalidProperty()
        return list(entries)

    return fake_collect, requested


def _config_info(rule_list=(), group_list=()) -> vim.cluster.ConfigInfoEx:
    config = vim.cluster.ConfigInfoEx()
    config.rule = list(rule_list)
    config.group = list(group_list)
    return config


def _vm_group(name: str, vms) -> vim.cluster.VmGroup:
    group = vim.cluster.VmGroup()
    group.name = name
    group.vm = list(vms)
    return group


def _vm_host_rule(name: str, vm_group_name: str, *, enabled=True) -> vim.cluster.VmHostRuleInfo:
    rule = vim.cluster.VmHostRuleInfo()
    rule.name = name
    rule.enabled = enabled
    rule.vmGroupName = vm_group_name
    return rule


def _affinity(name: str, vms, *, enabled=True, mandatory=True) -> vim.cluster.AffinityRuleSpec:
    rule = vim.cluster.AffinityRuleSpec()
    rule.name = name
    if enabled is not None:
        rule.enabled = enabled
    rule.mandatory = mandatory
    rule.vm = list(vms)
    return rule


def _anti_affinity(name: str, vms, *, enabled=True) -> vim.cluster.AntiAffinityRuleSpec:
    rule = vim.cluster.AntiAffinityRuleSpec()
    rule.name = name
    rule.enabled = enabled
    rule.vm = list(vms)
    return rule


def _state(moid: str, name: str, readiness: str = "ready") -> migration_blockers.VmReadiness:
    return migration_blockers.VmReadiness(
        moid=moid,
        name=name,
        readiness=readiness,
        blocking_findings=(),
        attention_findings=(),
        unmeasured_fields=(),
        usage_gaps=(),
    )


# ---------------------------------------------------------------------------
# Inventory: scope, empty result, read failures, unreadable fields
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_empty_scope_is_a_checked_empty_not_a_failure(monkeypatch):
    def empty_collect(si, obj_type, paths):
        return []

    monkeypatch.setattr(migration_inventory, "_collect", empty_collect)
    result = migration_inventory.collect_vm_facts(object())

    assert result.vms == ()
    assert result.scope_resolved is True
    assert "no vms matched" in result.note.lower()
    assert result.to_summary() == {"vms_total": 0}


@pytest.mark.unit
def test_unresolved_cluster_scope_raises_instead_of_reporting_zero(monkeypatch):
    cluster = CLUSTER_TYPE("domain-c1")
    host = HOST_TYPE("host-1")

    def fake_collect(si, obj_type, paths):
        if obj_type[0] is CLUSTER_TYPE:
            return [(cluster, {"name": "prod", "host": [host]})]
        if obj_type[0] is HOST_TYPE:
            return [(host, {"name": "esx-1"})]
        return []

    monkeypatch.setattr(migration_inventory, "_collect", fake_collect)
    with pytest.raises(migration_inventory.ScopeError, match="was not found"):
        migration_inventory.collect_vm_facts(
            object(), scope="cluster", scope_value="does-not-exist"
        )


@pytest.mark.unit
def test_inventory_read_failure_propagates_never_becomes_empty(monkeypatch):
    def boom(si, obj_type, paths):
        raise RuntimeError("permission denied")

    monkeypatch.setattr(migration_inventory, "_collect", boom)
    with pytest.raises(RuntimeError, match="permission denied"):
        migration_inventory.collect_vm_facts(object())


@pytest.mark.unit
def test_missing_config_is_unmeasured_with_every_config_derived_field_noted():
    facts = _facts("web-1", moid="vm-1", config=False)

    assert "config" in facts.incomplete_fields
    assert "specs" in facts.incomplete_fields
    assert "hardware_version" in facts.incomplete_fields
    assert "devices" in facts.incomplete_fields
    assert "encryption" in facts.incomplete_fields
    assert facts.encrypted is None


@pytest.mark.unit
def test_missing_devices_is_unmeasured_but_absent_snapshot_key_is_a_checked_zero():
    # vim.VirtualMachine.snapshot is optional: vCenter omits the key when the VM
    # has no snapshots. Absence is therefore a checked zero, not a read failure.
    # config.hardware.device is still a required collection: its absence stays
    # unmeasured.
    facts = _facts("web-1", moid="vm-1", devices_key=False, snapshot_key=False)
    assert "devices" in facts.incomplete_fields
    assert "snapshots" not in facts.incomplete_fields
    assert facts.snapshot_count == 0
    assert facts.snapshot_depth == 0
    assert facts.oldest_snapshot_age_days is None


@pytest.mark.unit
def test_snapshot_info_with_unreadable_root_list_is_unmeasured():
    info = vim.vm.SnapshotInfo()
    # rootSnapshotList is required on SnapshotInfo, so simulate the property
    # not coming back from vSphere by removing it from the instance state.
    info.__dict__.pop("rootSnapshotList", None)
    facts = _facts("web-1", moid="vm-1", snapshot=info)
    assert "snapshots" in facts.incomplete_fields
    assert facts.snapshot_count is None


@pytest.mark.unit
def test_empty_snapshot_list_is_a_checked_none():
    facts = _facts("web-1", moid="vm-1", snapshot=None)
    assert facts.snapshot_count == 0
    assert facts.snapshot_depth == 0
    assert "snapshots" not in facts.incomplete_fields


@pytest.mark.unit
def test_missing_usage_is_a_non_blocking_gap():
    facts = _facts("web-1", moid="vm-1", usage=False)
    assert set(facts.usage_gaps) == {"cpu_usage", "memory_usage", "storage_usage"}
    assert facts.incomplete_fields == ()


@pytest.mark.unit
def test_folder_scope_filters_by_resolved_path(monkeypatch):
    dc = vim.Datacenter("datacenter-1")
    root_vm = vim.Folder("group-v1")
    prod = vim.Folder("group-v2")
    fmap = {
        dc: ("DC1", None, True),
        root_vm: ("vm", dc, False),
        prod: ("prod", root_vm, False),
    }
    vm_prod = (VM_TYPE("vm-1"), _vm_props("prod-1", moid="vm-1", parent_vapp=None))
    vm_prod[1]["parent"] = prod
    vm_root = (VM_TYPE("vm-2"), _vm_props("root-1", moid="vm-2"))
    vm_root[1]["parent"] = root_vm

    def fake_collect(si, obj_type, paths):
        if obj_type[0] is VM_TYPE:
            return [vm_prod, vm_root]
        return []

    monkeypatch.setattr(migration_inventory, "_collect", fake_collect)
    monkeypatch.setattr(migration_inventory, "_folder_map", lambda si: fmap)

    result = migration_inventory.collect_vm_facts(object(), scope="folder", scope_value="/prod")
    assert [v.name for v in result.vms] == ["prod-1"]
    assert result.scope_resolved is True


@pytest.mark.unit
def test_vapp_scope_includes_descendant_vapps(monkeypatch):
    dc = vim.Datacenter("datacenter-1")
    root_vm = vim.Folder("group-v1")
    app = vim.VirtualApp("vapp-1")
    child = vim.VirtualApp("vapp-2")
    fmap = {
        dc: ("DC1", None, True),
        root_vm: ("vm", dc, False),
        app: ("app", root_vm, False),
        child: ("child", app, False),
    }
    vm_child = (VM_TYPE("vm-1"), _vm_props("child-vm", moid="vm-1", parent_vapp=child))
    vm_other = (VM_TYPE("vm-2"), _vm_props("other", moid="vm-2"))
    vm_other[1]["parent"] = root_vm

    def fake_collect(si, obj_type, paths):
        if obj_type[0] is VM_TYPE:
            return [vm_child, vm_other]
        return []

    monkeypatch.setattr(migration_inventory, "_collect", fake_collect)
    monkeypatch.setattr(migration_inventory, "_folder_map", lambda si: fmap)

    result = migration_inventory.collect_vm_facts(object(), scope="vapp", scope_value="app")
    assert [v.name for v in result.vms] == ["child-vm"]


# ---------------------------------------------------------------------------
# Blockers: tri-state, known blockers, unknown states
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_readiness_tri_state():
    clear = _facts("clear", moid="vm-1")
    blocked = _facts("gpu", moid="vm-2", devices=[_vgpu()])
    unknown = _facts("unknown", moid="vm-3", config=False)

    report = migration_blockers.evaluate_blockers((clear, blocked, unknown))
    states = {s.moid: s.readiness for s in report.states}

    assert states == {"vm-1": "ready", "vm-2": "blocked", "vm-3": "unmeasured"}
    assert report.summary["ready"] == 1
    assert report.summary["blocked"] == 1
    assert report.summary["unmeasured"] == 1


@pytest.mark.unit
@pytest.mark.parametrize(
    ("device", "kind"),
    [
        (_rdm_disk(), "rdm"),
        (_vgpu(), "vgpu"),
        (_directpath(), "direct_path"),
        (_usb(), "usb_passthrough"),
        (_flat_disk("sharingMultiWriter"), "multi_writer"),
    ],
)
def test_generic_blocking_devices(device, kind):
    facts = _facts("vm", moid="vm-1", devices=[device])
    report = migration_blockers.evaluate_blockers((facts,))

    assert report.states[0].readiness == "blocked"
    assert kind in report.blocker_counts
    assert any(f.kind == kind for f in report.findings)


@pytest.mark.unit
def test_encrypted_vm_and_fault_tolerance_are_blockers():
    encrypted = _facts("enc", moid="vm-1", key_id="key-1")
    ft = _facts("ft", moid="vm-2", ft="running")

    report = migration_blockers.evaluate_blockers((encrypted, ft))
    assert {s.moid: s.readiness for s in report.states} == {"vm-1": "blocked", "vm-2": "blocked"}
    assert "encrypted_vm" in report.blocker_counts
    assert "fault_tolerance" in report.blocker_counts


@pytest.mark.unit
def test_unknown_fault_tolerance_state_is_unmeasured_not_healthy():
    facts = _facts("vm", moid="vm-1", ft="something-new")
    report = migration_blockers.evaluate_blockers((facts,))
    state = report.states[0]

    assert state.readiness == "unmeasured"
    assert "ft_state" in state.unmeasured_fields
    assert state.blocking_findings == ()


@pytest.mark.unit
def test_long_snapshot_chain_is_a_blocker():
    facts = _facts("vm", moid="vm-1", snapshot=_snapshot_chain(4))
    report = migration_blockers.evaluate_blockers((facts,))
    assert report.states[0].readiness == "blocked"
    assert "snapshot_chain" in report.blocker_counts


@pytest.mark.unit
def test_old_hardware_version_is_attention_not_a_blocker():
    facts = _facts("vm", moid="vm-1", version="vmx-11")
    report = migration_blockers.evaluate_blockers((facts,))
    state = report.states[0]

    assert state.readiness == "ready"
    assert [f.kind for f in state.attention_findings] == ["old_hardware_version"]
    assert report.summary["attention"] == 1


@pytest.mark.unit
def test_unparseable_hardware_version_is_unmeasured():
    facts = _facts("vm", moid="vm-1", version="vmx-unknown")
    report = migration_blockers.evaluate_blockers((facts,))
    assert report.states[0].readiness == "unmeasured"
    assert "hardware_version" in report.states[0].unmeasured_fields


@pytest.mark.unit
def test_blocker_counts_count_vms_not_devices():
    facts = _facts("vm", moid="vm-1", devices=[_rdm_disk(), _rdm_disk()])
    report = migration_blockers.evaluate_blockers((facts,))
    assert report.blocker_counts["rdm"] == 1
    assert len([f for f in report.findings if f.kind == "rdm"]) == 2


# ---------------------------------------------------------------------------
# Dependencies: L1 declarative, no L2, cross-scope, unreadable rules
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_vapp_membership_is_l1_declarative_and_connects():
    app = vim.VirtualApp("vapp-1")
    a = _facts("a", moid="vm-1", parent_vapp=app)
    b = _facts("b", moid="vm-2", parent_vapp=app)

    groups = migration_dependencies.build_vapp_groups((a, b))
    assert len(groups) == 1
    group = groups[0]
    assert group.kind == "vapp"
    assert group.evidence_level == "L1_declarative"
    assert group.connects is True
    assert set(group.members) == {"vm-1", "vm-2"}


@pytest.mark.unit
def test_affinity_connects_anti_affinity_does_not():
    a = _facts("a", moid="vm-1")
    b = _facts("b", moid="vm-2")
    rules = [
        {"cluster": "cluster-a", "rule": _affinity("together", [_vm("vm-1"), _vm("vm-2")])},
        {"cluster": "cluster-a", "rule": _anti_affinity("apart", [_vm("vm-1"), _vm("vm-2")])},
    ]
    groups = migration_dependencies.build_rule_groups((a, b), rules)

    affinity = next(g for g in groups if g.kind == "drs_affinity")
    anti = next(g for g in groups if g.kind == "drs_anti_affinity")
    assert affinity.connects is True
    assert anti.connects is False
    assert affinity.evidence_level == anti.evidence_level == "L1_declarative"


@pytest.mark.unit
def test_disabled_affinity_rule_is_reported_but_not_applied():
    a = _facts("a", moid="vm-1")
    b = _facts("b", moid="vm-2")
    rules = [{"cluster": "c", "rule": _affinity("off", [_vm("vm-1"), _vm("vm-2")], enabled=False)}]
    groups = migration_dependencies.build_rule_groups((a, b), rules)

    group = groups[0]
    assert group.applied is False
    assert group.connects is False
    assert "disabled" in group.note.lower()


@pytest.mark.unit
def test_rule_crossing_scope_marks_in_scope_vm_unmeasured():
    a = _facts("a", moid="vm-1")
    rules = [
        {
            "cluster": "c",
            "rule": _affinity("spans-scope", [_vm("vm-1"), _vm("vm-outside")]),
        }
    ]
    result = migration_dependencies.build_rule_groups((a,), rules)

    assert result.unmeasured_vms == ("vm-1",)
    assert any(g.kind == "dependency_crosses_scope" for g in result.gaps)


@pytest.mark.unit
def test_cluster_configuration_is_read_as_one_object_never_by_base_typed_subpath(monkeypatch):
    # Old code asked for "configurationEx.rule". On a real 8.0.3 vCenter that
    # raises vmodl.query.InvalidProperty because configurationEx is declared as
    # vim.ComputeResource.ConfigInfo. The fake collector below reproduces that
    # rejection, so this test only passes when the whole object is requested.
    cluster = CLUSTER_TYPE("domain-c1")
    rules = [_affinity("together", [_vm("vm-1"), _vm("vm-2")])]
    config = _config_info(rules)
    fake_collect, requested = _rejecting_collector(
        [(cluster, {"name": "cluster-a", "configurationEx": config})]
    )
    monkeypatch.setattr(migration_dependencies, "_collect", fake_collect)
    vms = (_facts("a", moid="vm-1"), _facts("b", moid="vm-2"))

    result = migration_dependencies.collect_dependency_groups(object(), vms)

    requested_paths = {path for paths in requested for path in paths}
    assert "configurationEx" in requested_paths
    assert not any(path.startswith("configurationEx.") for path in requested_paths)
    group = next(g for g in result.groups if g.kind == "drs_affinity")
    assert group.members == ("vm-1", "vm-2")
    assert result.unmeasured_vms == ()


@pytest.mark.unit
def test_unreadable_cluster_config_marks_only_that_cluster_unmeasured(monkeypatch):
    # A missing configurationEx for one cluster must not turn every VM in the
    # scope unmeasured; only the affected cluster's VMs lose evidence.
    a = _facts("a", moid="vm-1")  # cluster-a
    b = replace(_facts("b", moid="vm-2"), cluster="cluster-b")
    config_a = _config_info()
    fake_collect, _requested = _rejecting_collector(
        [
            (CLUSTER_TYPE("domain-c1"), {"name": "cluster-a", "configurationEx": config_a}),
            (CLUSTER_TYPE("domain-c2"), {"name": "cluster-b"}),
        ]
    )
    monkeypatch.setattr(migration_dependencies, "_collect", fake_collect)

    result = migration_dependencies.collect_dependency_groups(object(), (a, b))

    assert result.unmeasured_vms == ("vm-2",)
    assert any(g.kind == "drs_rules_unreadable" for g in result.gaps)


@pytest.mark.unit
def test_vm_host_rule_members_resolve_from_vm_group_and_the_rule_is_reported(monkeypatch):
    # vim.cluster.VmHostRuleInfo has no .vm attribute. Its members are the VMs
    # of the named VmGroup in configurationEx.group. Before the fix this rule
    # was silently dropped (empty members -> continue).
    rule = _vm_host_rule("host-affinity", "web-group")
    groups = [_vm_group("web-group", [_vm("vm-1"), _vm("vm-2")])]
    config = _config_info([rule], groups)
    fake_collect, _requested = _rejecting_collector(
        [(CLUSTER_TYPE("domain-c1"), {"name": "cluster-a", "configurationEx": config})]
    )
    monkeypatch.setattr(migration_dependencies, "_collect", fake_collect)
    vms = (_facts("a", moid="vm-1"), _facts("b", moid="vm-2"))

    result = migration_dependencies.collect_dependency_groups(object(), vms)

    group = next(g for g in result.groups if g.kind == "drs_vm_host")
    assert group.members == ("vm-1", "vm-2")
    assert group.connects is False
    assert group.applied is True
    assert result.unmeasured_vms == ()


@pytest.mark.unit
def test_vm_host_rule_with_unknown_vm_group_is_a_reported_gap_not_a_silent_skip(monkeypatch):
    rule = _vm_host_rule("host-affinity", "missing-group")
    config = _config_info([rule], [])
    fake_collect, _requested = _rejecting_collector(
        [(CLUSTER_TYPE("domain-c1"), {"name": "cluster-a", "configurationEx": config})]
    )
    monkeypatch.setattr(migration_dependencies, "_collect", fake_collect)
    vms = (_facts("a", moid="vm-1"),)

    result = migration_dependencies.collect_dependency_groups(object(), vms)

    assert any(g.kind == "drs_rule_members_unresolved" for g in result.gaps)
    assert not any(g.kind == "drs_vm_host" for g in result.groups)


@pytest.mark.unit
def test_unreadable_drs_rules_leave_every_vm_unmeasured(monkeypatch):
    vm = _facts("a", moid="vm-1")

    def boom(si, obj_type, paths):
        raise vim.fault.NoPermission()

    monkeypatch.setattr(migration_dependencies, "_collect", boom)
    result = migration_dependencies.collect_dependency_groups(object(), (vm,))
    assert result.unmeasured_vms == ("vm-1",)
    assert any(g.kind == "drs_rules_unreadable" for g in result.gaps)


@pytest.mark.unit
def test_no_l2_traffic_is_stated_as_a_coverage_gap_every_time():
    vm = _facts("a", moid="vm-1")
    result = migration_dependencies.collect_dependency_groups(object(), (vm,))
    gap = next(g for g in result.gaps if g.kind == "l2_network_traffic")
    assert "not observed" in gap.message.lower() or "no l2" in gap.message.lower()


# ---------------------------------------------------------------------------
# Waves: connected components stay together, readiness orders them
# ---------------------------------------------------------------------------


@pytest.mark.unit
def test_components_merge_only_applied_connecting_groups():
    a = _facts("a", moid="vm-1")
    b = _facts("b", moid="vm-2")
    c = _facts("c", moid="vm-3")
    groups = (
        migration_dependencies.DependencyGroup(
            kind="drs_affinity",
            name="ab",
            evidence_level="L1_declarative",
            members=("vm-1", "vm-2"),
            connects=True,
            applied=True,
            note="",
        ),
        migration_dependencies.DependencyGroup(
            kind="drs_anti_affinity",
            name="ac",
            evidence_level="L1_declarative",
            members=("vm-1", "vm-3"),
            connects=False,
            applied=True,
            note="",
        ),
    )
    components = migration_waves.build_components((a, b, c), groups)
    assert sorted(components) == [("vm-1", "vm-2"), ("vm-3",)]


@pytest.mark.unit
def test_waves_keep_a_component_together_and_order_blocked_last():
    a = _facts("a", moid="vm-1")
    b = _facts("b", moid="vm-2")
    c = _facts("c", moid="vm-3")
    states = (
        _state("vm-1", "a", "blocked"),
        _state("vm-2", "b", "blocked"),
        _state("vm-3", "c", "ready"),
    )
    groups = (
        migration_dependencies.DependencyGroup(
            kind="drs_affinity",
            name="ab",
            evidence_level="L1_declarative",
            members=("vm-1", "vm-2"),
            connects=True,
            applied=True,
            note="",
        ),
    )
    plan = migration_waves.build_waves((a, b, c), states, groups, max_vms_per_wave=25)

    assert len(plan.waves) == 2
    assert plan.waves[0].members == ("vm-3",)
    assert plan.waves[1].members == ("vm-1", "vm-2")
    assert plan.waves[1].blocked == 2


@pytest.mark.unit
def test_oversized_component_is_kept_whole_and_noted():
    vms = tuple(_facts(f"vm{i}", moid=f"vm-{i}") for i in range(1, 4))
    states = tuple(_state(f"vm-{i}", f"vm{i}") for i in range(1, 4))
    groups = (
        migration_dependencies.DependencyGroup(
            kind="vapp",
            name="all",
            evidence_level="L1_declarative",
            members=("vm-1", "vm-2", "vm-3"),
            connects=True,
            applied=True,
            note="",
        ),
    )
    plan = migration_waves.build_waves(vms, states, groups, max_vms_per_wave=2)

    assert len(plan.waves) == 1
    assert plan.waves[0].oversized is True
    assert "exceed" in " ".join(plan.notes).lower()


@pytest.mark.unit
def test_waves_refuse_a_vm_without_a_readiness_state():
    vm = _facts("a", moid="vm-1")
    with pytest.raises(ValueError, match="vm-1"):
        migration_waves.build_waves((vm,), (), (), max_vms_per_wave=10)


# ---------------------------------------------------------------------------
# Orchestration: summary, coverage gaps, details, candidates
# ---------------------------------------------------------------------------


def _inventory(*vms: migration_inventory.VmFacts) -> migration_inventory.InventoryResult:
    return migration_inventory.InventoryResult(
        vms=tuple(vms),
        scope_kind="all",
        scope_value=None,
        scope_resolved=True,
        note="No VMs matched the requested scope." if not vms else "scope ok",
        coverage_gaps=(),
    )


def _assessment_fakes(monkeypatch, inventory, dependencies=None):
    monkeypatch.setattr(migration_assessment, "collect_vm_facts", lambda *a, **k: inventory)
    monkeypatch.setattr(
        migration_assessment,
        "collect_dependency_groups",
        lambda *a, **k: (
            dependencies
            or migration_dependencies.DependencyResult(groups=(), gaps=(), unmeasured_vms=())
        ),
    )


@pytest.mark.parametrize("enabled, readiness", [(None, "unmeasured"), (False, "ready")])
def test_affinity_unknown_state_cannot_produce_ready_waves(monkeypatch, enabled, readiness):
    vms = (_facts("a", moid="vm-1"), _facts("b", moid="vm-2"))
    rule = _affinity("together", [_vm("vm-1"), _vm("vm-2")], enabled=enabled)
    monkeypatch.setattr(migration_assessment, "collect_vm_facts", lambda *a, **k: _inventory(*vms))
    config = _config_info([rule])
    monkeypatch.setattr(migration_dependencies, "_collect", lambda *a: [
        (object(), {"name": "cluster-a", "configurationEx": config})
    ])
    assessment = migration_assessment.get_migration_assessment(object(), "vc", include_details=True)
    candidates = migration_assessment.list_migration_candidates(object(), "vc")
    assert assessment["summary"][readiness] == 2
    assert {row["readiness"] for row in candidates["items"]} == {readiness}
    assert sum(wave[readiness] for wave in assessment["waves"]["items"]) == 2


@pytest.mark.unit
def test_assessment_summary_is_default_and_details_are_on_demand(monkeypatch):
    vms = (
        _facts("ready", moid="vm-1"),
        _facts("gpu", moid="vm-2", devices=[_vgpu()]),
        _facts("unknown", moid="vm-3", config=False),
    )
    _assessment_fakes(monkeypatch, _inventory(*vms))

    result = migration_assessment.get_migration_assessment(object(), "vc-1")

    assert result["details_included"] is False
    assert result["vms"] is None
    assert result["blocker_findings"] is None
    assert result["dependencies"] is None
    assert result["summary"]["vms_total"] == 3
    assert result["summary"]["ready"] == 1
    assert result["summary"]["blocked"] == 1
    assert result["summary"]["unmeasured"] == 1
    assert result["summary"]["wave_count"] == 3

    details = migration_assessment.get_migration_assessment(
        object(), "vc-1", include_details=True, limit=2
    )
    assert details["vms"]["total"] == 3
    assert details["vms"]["returned"] == 2
    assert details["vms"]["truncated"] is True
    assert details["blocker_findings"]["total"] >= 1


@pytest.mark.unit
def test_assessment_keeps_empty_scope_green_and_states_no_vms(monkeypatch):
    _assessment_fakes(monkeypatch, _inventory())
    result = migration_assessment.get_migration_assessment(object(), "vc-1")

    assert result["summary"]["vms_total"] == 0
    assert result["summary"]["wave_count"] == 0
    # One name for one value: the duplicate "waves" summary key was removed.
    assert "waves" not in result["summary"]
    assert result["scope"]["resolved"] is True
    assert "no vms matched" in result["scope"]["note"].lower()
    assert result["details_included"] is False


@pytest.mark.unit
def test_assessment_always_reports_cross_skill_and_l2_gaps(monkeypatch):
    vm = _facts("a", moid="vm-1")
    _assessment_fakes(monkeypatch, _inventory(vm))
    result = migration_assessment.get_migration_assessment(object(), "vc-1")

    kinds = {g["kind"] for g in result["coverage_gaps"]}
    for expected in (
        "unsupported_guest_os",
        "nsx_security_dependency",
        "avi_dependency",
        "vks_namespace_dependency",
        "aria_rightsizing",
        "target_platform_profile",
        "l2_network_traffic",
    ):
        assert expected in kinds
    assert any("does not import" in n.lower() for n in result["notes"])


@pytest.mark.unit
def test_dependency_unmeasured_vms_are_lifted_into_readiness(monkeypatch):
    vm = _facts("a", moid="vm-1")
    deps = migration_dependencies.DependencyResult(
        groups=(),
        gaps=(
            migration_inventory.CoverageGap(
                kind="drs_rules_unreadable",
                message="DRS rules could not be read.",
                affected=1,
            ),
        ),
        unmeasured_vms=("vm-1",),
    )
    _assessment_fakes(monkeypatch, _inventory(vm), deps)

    result = migration_assessment.get_migration_assessment(object(), "vc-1")
    assert result["summary"]["ready"] == 0
    assert result["summary"]["unmeasured"] == 1


@pytest.mark.unit
def test_assessment_rejects_bad_limits_and_scope(monkeypatch):
    _assessment_fakes(monkeypatch, _inventory())
    with pytest.raises(ValueError, match="limit"):
        migration_assessment.get_migration_assessment(object(), "vc-1", limit=0)
    with pytest.raises(migration_inventory.ScopeError, match="Unknown scope"):
        migration_assessment.get_migration_assessment(object(), "vc-1", scope="tag")
    with pytest.raises(migration_inventory.ScopeError, match="scope_value"):
        migration_assessment.get_migration_assessment(object(), "vc-1", scope="cluster")


@pytest.mark.unit
def test_candidates_are_a_paginated_envelope_with_readiness_filter(monkeypatch):
    vms = (
        _facts("a", moid="vm-1"),
        _facts("b", moid="vm-2", devices=[_vgpu()]),
    )
    _assessment_fakes(monkeypatch, _inventory(*vms))

    all_rows = migration_assessment.list_migration_candidates(object(), "vc-1", limit=1)
    assert all_rows["returned"] == 1
    assert all_rows["total"] == 2
    assert all_rows["truncated"] is True
    assert all_rows["counts"]["blocked"] == 1

    blocked = migration_assessment.list_migration_candidates(
        object(), "vc-1", readiness="blocked", limit=10
    )
    assert [r["moid"] for r in blocked["items"]] == ["vm-2"]


@pytest.mark.unit
def test_candidates_put_blocked_first_then_unmeasured_then_ready(monkeypatch):
    # Names deliberately disagree with the readiness order: if the sort used
    # names or the wrong tri-state rank, this fails.
    vms = (
        _facts("a-ready", moid="vm-1"),
        _facts("z-blocked", moid="vm-2", devices=[_vgpu()]),
        _facts("m-unknown", moid="vm-3", config=False),
    )
    _assessment_fakes(monkeypatch, _inventory(*vms))

    result = migration_assessment.list_migration_candidates(object(), "vc-1", limit=10)

    assert [row["readiness"] for row in result["items"]] == ["blocked", "unmeasured", "ready"]
    assert [row["moid"] for row in result["items"]] == ["vm-2", "vm-3", "vm-1"]
    assert result["counts"] == {"ready": 1, "unmeasured": 1, "blocked": 1}


@pytest.mark.parametrize("failed", [False, True])
def test_real_collector_keeps_snapshot_fault_distinct_from_unset(failed):
    from types import SimpleNamespace as N
    from vmware_monitor.ops._collect import _collect, _collect_objects

    class View(vim.view.ContainerView):
        def Destroy(self):
            pass

    vm = vim.VirtualMachine("vm-1")
    props = _vm_props("probe", snapshot_key=False)
    fault = vmodl.query.PropertyCollector.MissingProperty(
        path="snapshot", fault=vmodl.fault.SystemError(reason="unreadable")
    )
    obj = N(obj=vm, propSet=[N(name=k, val=v) for k, v in props.items()],
            missingSet=[fault] if failed else [])
    content = N(rootFolder=None,
                viewManager=N(CreateContainerView=lambda *args: View("test-view")),
                propertyCollector=N(RetrievePropertiesEx=lambda *args: N(objects=[obj], token=None)))
    si = N(RetrieveContent=lambda: content)
    for rows in (_collect(si, [vim.VirtualMachine], ["snapshot"]),
                 _collect_objects(si, [vm], vim.VirtualMachine, ["snapshot"])):
        facts = migration_inventory.build_vm_facts(*rows[0], _ctx())
        state = migration_blockers.evaluate_blockers([facts]).states[0]
        assert facts.snapshot_count == (None if failed else 0)
        assert ("snapshots" in facts.incomplete_fields) is failed
        assert state.readiness == ("unmeasured" if failed else "ready")
        assert "snapshot" not in rows[0][1]  # no synthetic public property keys
