"""Read-only migration-assessment MCP tools.

Registered on the shared ``mcp`` instance by importing this module at the bottom
of ``server.py``. Both tools are READ-only and use ``Optional[X]`` (FastMCP
reflects these signatures; PEP 604 unions break older mcp/pydantic paths).

The assessment deliberately uses vSphere-native evidence only and imports no
other skill. NSX / AVI / Aria / VKS evidence is reported as ``unmeasured``.
"""

from __future__ import annotations

from typing import Optional

from vmware_policy import vmware_tool

from vmware_monitor.mcp_server.server import (
    _catch_tool_errors,
    _get_connection,
    _get_target_config,
    mcp,
)

_READ_ONLY = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}


@mcp.tool(annotations=_READ_ONLY)
@vmware_tool(risk_level="low")
@_catch_tool_errors
def get_migration_assessment(
    target: Optional[str] = None,
    scope: str = "all",
    scope_value: Optional[str] = None,
    include_details: bool = False,
    limit: Optional[int] = None,
    wave_limit: int = 10,
    max_vms_per_wave: int = 25,
    destination: Optional[str] = None,
) -> dict:
    """[READ] Summarise migration readiness for VMs in a scope (blockers, L1 deps, waves).

    When to use: before a migration or platform change, to see which VMs have
    vSphere-native blockers (RDM, vGPU/DirectPath, Fault Tolerance, encryption,
    multi-writer disks, USB passthrough, long snapshot chains), which VMs could
    not be fully measured, how declarative dependencies group them, and an
    advisory wave order. This does not execute a migration and does not judge
    target-platform compatibility.

    Returns by default: target, scope, summary counts, an advisory wave table,
    coverage gaps, and method notes. Details (per-VM readiness, blocker findings,
    dependency groups) are omitted unless include_details=True. Every gap kind is
    explicit: NSX/AVI/Aria/VKS evidence, guest-OS support and target profiles are
    unmeasured, and no L2 traffic was observed.

    Gotchas: scope is one of all|cluster|folder|vapp; cluster/folder/vapp require
    scope_value and an unknown value is a teaching error, never a zero-VM answer.
    A VM is ready only when every required field was read and no blocker was
    found. Read-only applies to vSphere: this tool never modifies or migrates
    anything there. When destination is set, it deliberately writes local
    offline HTML + CSV report files to that host directory (an explicit optional
    side effect); over a network transport the directory must be inside
    VMWARE_MCP_FILE_ROOT, and the server's configuration directories are always
    refused. The default writes no file.

    Args:
        target: vCenter/ESXi target from config (default if omitted).
        scope: all | cluster | folder | vapp (default all).
        scope_value: cluster name, folder path (e.g. /Colocation), or vApp name/MoID.
        include_details: Add top-N VM, blocker and dependency envelopes (raise limit to see more).
        limit: Max rows per detailed envelope (default 50; ignored without details).
        wave_limit: Max waves returned (default 10).
        max_vms_per_wave: Advisory maximum per wave (default 25).
        destination: Host directory for the HTML/CSV report (None = no file).
    """
    from vmware_monitor.ops.migration_assessment import (
        get_migration_assessment as _assess,
    )

    si = _get_connection(target)
    target_config = _get_target_config(target)
    return _assess(
        si,
        target_config.name,
        scope=scope,
        scope_value=scope_value,
        include_details=include_details,
        limit=limit,
        wave_limit=wave_limit,
        max_vms_per_wave=max_vms_per_wave,
        destination=destination,
    )


@mcp.tool(annotations=_READ_ONLY)
@vmware_tool(risk_level="low")
@_catch_tool_errors
def list_migration_candidates(
    target: Optional[str] = None,
    scope: str = "all",
    scope_value: Optional[str] = None,
    name_filter: Optional[str] = None,
    readiness: Optional[str] = None,
    limit: int = 50,
) -> dict:
    """[READ] Top-N per-VM migration readiness rows (blocked / unmeasured / ready).

    When to use: to focus on the worst VMs without pulling the full assessment
    detail, or to filter to the VMs that still need work (readiness=blocked) or
    evidence (readiness=unmeasured). Use get_migration_assessment for the
    summary, wave table and coverage gaps.

    Returns the family list envelope {items, returned, limit, total, truncated,
    hint} plus target, scope and readiness counts. Rows are ordered blocked,
    then unmeasured, then ready; each row names blocker kinds, attention kinds,
    unmeasured fields and usage gaps.

    This is a top-N page, not offset paging. If truncated is true, raise limit
    or narrow with name_filter/readiness/scope to see the rest.

    Gotchas: ready means "readable and no blocker found", not a target-platform
    guarantee. A VM with any unread required field is unmeasured, never ready.
    Read-only against vSphere.

    Args:
        target: vCenter/ESXi target from config (default if omitted).
        scope: all | cluster | folder | vapp (default all).
        scope_value: cluster name, folder path, or vApp name/MoID.
        name_filter: Case-insensitive substring of the VM name.
        readiness: blocked | unmeasured | ready (None = all).
        limit: Max rows to return (default 50; raise it or filter for the rest).
    """
    from vmware_monitor.ops.migration_assessment import (
        list_migration_candidates as _list,
    )

    si = _get_connection(target)
    target_config = _get_target_config(target)
    return _list(
        si,
        target_config.name,
        scope=scope,
        scope_value=scope_value,
        name_filter=name_filter,
        readiness=readiness,
        limit=limit,
    )
