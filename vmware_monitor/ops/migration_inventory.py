"""Read-only inventory facts for a migration assessment.

Only properties vSphere itself exposes are collected. A property that could
not be read is recorded as an *incomplete field* on the VM: downstream code
turns that into ``unmeasured``, never into "nothing wrong".

``vim.VirtualMachine.snapshot`` is optional: vCenter omits the key when the VM
has no snapshots, so an absent key is a checked zero. A ``SnapshotInfo`` whose
root list cannot be read stays ``unmeasured``. Required collections such as
``config.hardware.device`` remain unmeasured when absent.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from pyVmomi import vim

from vmware_monitor.ops._collect import _collect
from vmware_monitor.ops.inventory import _folder_map, _resolve_folder_path

if TYPE_CHECKING:
    from pyVmomi.vim import ServiceInstance

SCOPES = ("all", "cluster", "folder", "vapp")

_VM_PROPS = [
    "name",
    "parent",
    "config",
    "config.version",
    "config.hardware.numCPU",
    "config.hardware.memoryMB",
    "config.guestFullName",
    "config.guestId",
    "config.template",
    "config.keyId",
    "config.hardware.device",
    "runtime.powerState",
    "runtime.host",
    "runtime.faultToleranceState",
    "summary.storage.committed",
    "summary.storage.uncommitted",
    "summary.quickStats.overallCpuUsage",
    "summary.quickStats.guestMemoryUsage",
    "datastore",
    "network",
    "snapshot",
    "parentVApp",
]

#: Fields whose absence means a readiness judgement cannot be made.
_BLOCKING_FIELDS = (
    "config",
    "specs",
    "hardware_version",
    "devices",
    "encryption",
    "snapshots",
    "ft_state",
    "host",
)
#: Fields whose absence only weakens the sizing/usage picture.
_USAGE_FIELDS = ("cpu_usage", "memory_usage", "storage_usage", "guest_os")


class ScopeError(ValueError):
    """The requested assessment scope cannot be resolved or is not supported."""


@dataclass(frozen=True)
class CoverageGap:
    """Something this assessment deliberately could not observe."""

    kind: str
    message: str
    affected: int | None = None

    def to_dict(self) -> dict:
        return {"kind": self.kind, "message": self.message, "affected": self.affected}


@dataclass(frozen=True)
class InventoryContext:
    """Names resolved in batched passes, so per-VM rows need no SOAP round trips."""

    host_names: dict
    host_clusters: dict
    datastore_names: dict
    network_names: dict
    folder_map: dict
    vapp_names: dict
    cluster_names: tuple[str, ...]


@dataclass(frozen=True)
class DeviceFacts:
    kind: str
    label: str
    detail: str


@dataclass(frozen=True)
class VmFacts:
    """One VM's observed facts. ``None`` means "could not be read", not "zero"."""

    moid: str
    name: str
    folder_path: str
    power_state: str | None
    is_template: bool | None
    cluster: str | None
    host: str | None
    cpus: int | None
    memory_mb: int | None
    guest_os: str | None
    hardware_version: str | None
    hardware_version_number: int | None
    storage_committed_bytes: int | None
    storage_uncommitted_bytes: int | None
    cpu_usage_mhz: int | None
    memory_usage_mb: int | None
    datastores: tuple[str, ...]
    networks: tuple[str, ...]
    snapshot_count: int | None
    snapshot_depth: int | None
    oldest_snapshot_age_days: int | None
    ft_state: str | None
    encrypted: bool | None
    devices: tuple[DeviceFacts, ...]
    parent_vapp_moid: str | None
    parent_vapp_name: str | None
    incomplete_fields: tuple[str, ...]
    usage_gaps: tuple[str, ...]


@dataclass(frozen=True)
class InventoryResult:
    vms: tuple[VmFacts, ...]
    scope_kind: str
    scope_value: str | None
    scope_resolved: bool
    note: str
    coverage_gaps: tuple[CoverageGap, ...]

    def to_summary(self) -> dict:
        return {"vms_total": len(self.vms)}


def _moid(ref) -> str | None:
    return str(getattr(ref, "_moId", "") or "") or None


def _name_or_moid(ref, names: dict) -> str | None:
    if ref is None:
        return None
    return names.get(ref) or _moid(ref)


def _parse_hardware_version(version: str | None) -> int | None:
    if not isinstance(version, str) or not version.startswith("vmx-"):
        return None
    tail = version[len("vmx-") :]
    return int(tail) if tail.isdecimal() else None


def _age_days(value) -> int | None:
    if not isinstance(value, datetime):
        return None
    moment = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    seconds = (datetime.now(timezone.utc) - moment).total_seconds()
    return max(0, int(seconds // 86400))


def _snapshot_stats(info) -> tuple[int | None, int | None, int | None]:
    """Return ``(count, max_depth, oldest_age_days)`` for a SnapshotInfo.

    ``info is None`` is a checked zero. A SnapshotInfo whose root list is
    missing is unmeasured: an empty list would be a guess.
    """
    if info is None:
        return 0, 0, None
    roots = getattr(info, "rootSnapshotList", None)
    if roots is None:
        return None, None, None
    count = 0
    depth = 0
    oldest: datetime | None = None
    stack = [(tree, 1) for tree in roots]
    while stack:
        tree, level = stack.pop()
        count += 1
        depth = max(depth, level)
        created = getattr(tree, "createTime", None)
        if isinstance(created, datetime):
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            if oldest is None or created < oldest:
                oldest = created
        for child in getattr(tree, "childSnapshotList", None) or []:
            stack.append((child, level + 1))
    return count, depth, _age_days(oldest)


def _device_facts(devices: Iterable) -> tuple[DeviceFacts, ...]:
    """Classify the device kinds relevant to a migration, without guessing."""
    facts: list[DeviceFacts] = []
    for device in devices or ():
        # pyVmomi's type.__name__ is the fully qualified vmodl name
        # (``vim.vm.device.VirtualDisk.RawDiskMappingVer1BackingInfo``).
        label = type(device).__name__.rsplit(".", 1)[-1]
        backing = getattr(device, "backing", None)
        backing_label = type(backing).__name__.rsplit(".", 1)[-1] if backing is not None else ""

        if isinstance(device, vim.vm.device.VirtualDisk):
            if backing_label.startswith("RawDisk"):
                facts.append(DeviceFacts("rdm", label, backing_label))
            sharing = getattr(backing, "sharing", None) if backing is not None else None
            if sharing == "sharingMultiWriter":
                facts.append(
                    DeviceFacts("multi_writer", label, f"{backing_label} sharingMultiWriter")
                )
        elif isinstance(device, vim.vm.device.VirtualPCIPassthrough):
            if backing_label == "VmiopBackingInfo":
                vgpu = getattr(backing, "vgpu", None)
                facts.append(DeviceFacts("vgpu", label, str(vgpu) if vgpu else "vGPU"))
            elif backing_label == "DeviceBackingInfo":
                name = getattr(backing, "deviceName", None)
                facts.append(DeviceFacts("direct_path", label, str(name) if name else "DirectPath"))
        elif isinstance(device, vim.vm.device.VirtualUSB):
            facts.append(DeviceFacts("usb_passthrough", label, "USB passthrough"))
    # Stable order: callers and reports should not depend on device enumeration order.
    return tuple(sorted(facts, key=lambda f: (f.kind, f.label, f.detail)))


def build_vm_facts(obj, props: dict, context: InventoryContext) -> VmFacts:
    """Turn one batched property dict into immutable facts, marking every gap."""
    incomplete: list[str] = []
    usage_gaps: list[str] = []

    moid = str(getattr(obj, "_moId", "") or "")
    name = props.get("name")
    if not isinstance(name, str) or not name:
        name = moid or "unknown"  # name is not readiness evidence

    has_config = props.get("config") is not None and "config" in props
    if not has_config:
        incomplete.extend(["config", "specs", "hardware_version", "devices", "encryption"])

    version = props.get("config.version") if has_config else None
    version_number = _parse_hardware_version(version)
    if has_config and version is None:
        incomplete.append("hardware_version")

    cpus = props.get("config.hardware.numCPU") if has_config else None
    memory_mb = props.get("config.hardware.memoryMB") if has_config else None
    if has_config and (cpus is None or memory_mb is None):
        incomplete.append("specs")

    guest_os = props.get("config.guestFullName") if has_config else None
    if not isinstance(guest_os, str) or not guest_os:
        usage_gaps.append("guest_os")

    template = props.get("config.template") if has_config else None
    is_template = bool(template) if isinstance(template, bool) else None

    devices = props.get("config.hardware.device") if has_config else None
    if devices is None:
        incomplete.append("devices")
        device_facts: tuple[DeviceFacts, ...] = ()
    else:
        device_facts = _device_facts(devices)

    encrypted = bool(props.get("config.keyId")) if has_config else None
    if has_config and encrypted is not None and "config.keyId" not in props:
        encrypted = False  # keyId is unset on an unencrypted VM

    # ``snapshot`` is optional; vCenter omits it when the VM has no snapshots.
    # ``_snapshot_stats(None)`` is therefore a checked zero. It returns
    # ``(None, None, None)`` only when a SnapshotInfo's root list is unreadable.
    snapshot_failed = any(
        path == "snapshot" or path.startswith("snapshot.")
        for path in getattr(props, "missing_paths", ())
    )
    snap_count, snap_depth, snap_age = (
        (None, None, None) if snapshot_failed else _snapshot_stats(props.get("snapshot"))
    )
    if snap_count is None:
        incomplete.append("snapshots")

    if "runtime.faultToleranceState" not in props:
        incomplete.append("ft_state")
        ft_state = None
    else:
        ft_state = props.get("runtime.faultToleranceState")

    host_ref = props.get("runtime.host")
    if host_ref is None:
        incomplete.append("host")
        host_name = cluster_name = None
    else:
        host_name = _name_or_moid(host_ref, context.host_names)
        cluster_name = context.host_clusters.get(host_ref)

    datastores: tuple[str, ...]
    if "datastore" not in props:
        datastores = ()
    else:
        datastores = tuple(
            sorted(
                str(_name_or_moid(ref, context.datastore_names))
                for ref in (props.get("datastore") or [])
            )
        )

    networks: tuple[str, ...]
    if "network" not in props:
        networks = ()
    else:
        networks = tuple(
            sorted(
                str(_name_or_moid(ref, context.network_names))
                for ref in (props.get("network") or [])
            )
        )

    committed = props.get("summary.storage.committed")
    uncommitted = props.get("summary.storage.uncommitted")
    if committed is None or uncommitted is None:
        usage_gaps.append("storage_usage")
        committed = uncommitted = None

    cpu_usage = props.get("summary.quickStats.overallCpuUsage")
    if cpu_usage is None:
        usage_gaps.append("cpu_usage")
    memory_usage = props.get("summary.quickStats.guestMemoryUsage")
    if memory_usage is None:
        usage_gaps.append("memory_usage")

    parent_vapp = props.get("parentVApp")
    parent_vapp_moid = _moid(parent_vapp) if parent_vapp is not None else None
    parent_vapp_name = None
    if parent_vapp is not None:
        parent_vapp_name = context.vapp_names.get(parent_vapp) or getattr(parent_vapp, "name", None)

    folder_path = _resolve_folder_path(props.get("parent"), context.folder_map)

    return VmFacts(
        moid=moid,
        name=name,
        folder_path=folder_path,
        power_state=props.get("runtime.powerState"),
        is_template=is_template,
        cluster=cluster_name,
        host=host_name,
        cpus=cpus if isinstance(cpus, int) else None,
        memory_mb=memory_mb if isinstance(memory_mb, int) else None,
        guest_os=guest_os if isinstance(guest_os, str) and guest_os else None,
        hardware_version=version if isinstance(version, str) else None,
        hardware_version_number=version_number,
        storage_committed_bytes=committed if isinstance(committed, int) else None,
        storage_uncommitted_bytes=uncommitted if isinstance(uncommitted, int) else None,
        cpu_usage_mhz=cpu_usage if isinstance(cpu_usage, int) else None,
        memory_usage_mb=memory_usage if isinstance(memory_usage, int) else None,
        datastores=datastores,
        networks=networks,
        snapshot_count=snap_count,
        snapshot_depth=snap_depth,
        oldest_snapshot_age_days=snap_age,
        ft_state=ft_state if isinstance(ft_state, str) else None,
        encrypted=encrypted,
        devices=device_facts,
        parent_vapp_moid=parent_vapp_moid,
        parent_vapp_name=parent_vapp_name,
        incomplete_fields=tuple(sorted(set(incomplete), key=_BLOCKING_FIELDS.index)),
        usage_gaps=tuple(sorted(set(usage_gaps), key=_USAGE_FIELDS.index)),
    )


def _build_context(si: ServiceInstance) -> tuple[InventoryContext, list[CoverageGap]]:
    """Resolve names and scopes once for all VMs, recording unreadable sections."""
    gaps: list[CoverageGap] = []
    host_names: dict = {}
    host_clusters: dict = {}
    datastore_names: dict = {}
    network_names: dict = {}
    vapp_names: dict = {}
    cluster_names: list[str] = []

    try:
        for host, props in _collect(si, [vim.HostSystem], ["name", "parent"]):
            host_names[host] = props.get("name", "") or _moid(host) or ""
    except Exception as exc:  # pyVmomi faults are not all vim.fault.Fault subclasses
        gaps.append(
            CoverageGap("host_names", f"Host names could not be read ({type(exc).__name__}).")
        )

    try:
        for cluster, props in _collect(si, [vim.ClusterComputeResource], ["name", "host"]):
            cluster_name = props.get("name", "") or _moid(cluster) or ""
            cluster_names.append(cluster_name)
            for host in props.get("host") or []:
                host_clusters[host] = cluster_name
    except Exception as exc:
        gaps.append(
            CoverageGap("cluster_names", f"Cluster names could not be read ({type(exc).__name__}).")
        )

    try:
        for store, props in _collect(si, [vim.Datastore], ["name"]):
            datastore_names[store] = props.get("name", "") or _moid(store) or ""
    except Exception as exc:
        gaps.append(
            CoverageGap(
                "datastore_names", f"Datastore names could not be read ({type(exc).__name__})."
            )
        )

    try:
        for network, props in _collect(si, [vim.Network], ["name"]):
            network_names[network] = props.get("name", "") or _moid(network) or ""
    except Exception as exc:
        gaps.append(
            CoverageGap("network_names", f"Network names could not be read ({type(exc).__name__}).")
        )

    try:
        fmap = _folder_map(si)
    except Exception as exc:
        fmap = {}
        gaps.append(
            CoverageGap(
                "folder_inventory", f"Folder paths could not be read ({type(exc).__name__})."
            )
        )
    for obj, entry in fmap.items():
        if isinstance(obj, vim.VirtualApp):
            vapp_names[obj] = entry[0]

    return (
        InventoryContext(
            host_names=host_names,
            host_clusters=host_clusters,
            datastore_names=datastore_names,
            network_names=network_names,
            folder_map=fmap,
            vapp_names=vapp_names,
            cluster_names=tuple(sorted(cluster_names)),
        ),
        gaps,
    )


def _normalize_folder(value: str) -> str:
    cleaned = "/" + value.strip().strip("/")
    return "/" if cleaned == "/" else cleaned.rstrip("/")


def _folder_paths(fmap: dict) -> set[str]:
    paths = set()
    for obj, entry in fmap.items():
        if entry[2]:  # Datacenter itself
            continue
        paths.add(_resolve_folder_path(obj, fmap))
    return paths


def _vapp_contains(start_ref, target, fmap: dict) -> bool:
    """Walk a VM's Folder/vApp ancestors looking for the requested vApp."""
    current = start_ref
    while current is not None:
        if current == target:
            return True
        entry = fmap.get(current)
        if entry is None:
            return False
        current = entry[1]
    return False


def _filter_scope(
    vms: list[VmFacts],
    raw: list[tuple[object, dict]],
    scope: str,
    scope_value: str | None,
    context: InventoryContext,
) -> list[VmFacts]:
    if scope == "all":
        return vms
    value = (scope_value or "").strip()
    if not value:
        raise ScopeError(f"scope_value is required when scope={scope!r}.")

    if scope == "cluster":
        matches = [n for n in context.cluster_names if n == value]
        if not matches:
            raise ScopeError(
                f"Cluster {value!r} was not found. Known clusters: "
                f"{', '.join(context.cluster_names) or 'none'}. "
                "Check the name with list_all_clusters."
            )
        return [vm for vm in vms if vm.cluster == matches[0]]

    if scope == "folder":
        target = _normalize_folder(value)
        if target not in _folder_paths(context.folder_map):
            raise ScopeError(
                f"Folder {value!r} was not found. Use list_virtual_machines folder_path values "
                "or select scope='cluster'."
            )
        return [vm for vm in vms if vm.folder_path == target]

    if scope == "vapp":
        refs = [obj for obj in context.folder_map if isinstance(obj, vim.VirtualApp)]
        target = next(
            (obj for obj in refs if context.vapp_names.get(obj) == value or _moid(obj) == value),
            None,
        )
        if target is None:
            raise ScopeError(
                f"vApp {value!r} was not found. Known vApps: "
                f"{', '.join(sorted(context.vapp_names.values())) or 'none'}."
            )
        props_by_moid = {str(getattr(obj, "_moId", "") or ""): props for obj, props in raw}
        return [
            vm
            for vm in vms
            if _vapp_contains(
                (props_by_moid.get(vm.moid) or {}).get("parentVApp")
                or (props_by_moid.get(vm.moid) or {}).get("parent"),
                target,
                context.folder_map,
            )
        ]

    raise ScopeError(f"Unknown scope {scope!r}. Use one of: {', '.join(SCOPES)}.")


def collect_vm_facts(
    si: ServiceInstance,
    scope: str = "all",
    scope_value: str | None = None,
) -> InventoryResult:
    """Collect migration-relevant facts for the VMs in ``scope``.

    The scope is resolved against names read from vSphere; an unknown cluster /
    folder / vApp raises :class:`ScopeError` rather than returning zero VMs.
    A VM inventory read failure propagates. An empty, successfully read scope
    is a checked empty: ``vms == ()`` and a note, not an error.
    """
    if scope not in SCOPES:
        raise ScopeError(f"Unknown scope {scope!r}. Use one of: {', '.join(SCOPES)}.")

    context, gaps = _build_context(si)
    raw = _collect(si, [vim.VirtualMachine], _VM_PROPS)
    facts = [build_vm_facts(obj, props, context) for obj, props in raw]
    facts.sort(key=lambda vm: (vm.name.lower(), vm.moid))
    facts = _filter_scope(facts, raw, scope, scope_value, context)

    note = (
        f"Scope matched {len(facts)} VMs."
        if facts
        else "No VMs matched the requested scope. This is a checked empty result, not an error."
    )
    return InventoryResult(
        vms=tuple(facts),
        scope_kind=scope,
        scope_value=scope_value,
        scope_resolved=True,
        note=note,
        coverage_gaps=tuple(gaps),
    )
