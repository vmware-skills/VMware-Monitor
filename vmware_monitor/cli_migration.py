"""Read-only CLI commands for the migration assessment.

    migration assess       summary, waves and coverage gaps (optionally details/file)
    migration candidates   paginated per-VM readiness

Both are read-only. A ``--destination`` report is an explicit local write and
goes through the same host-path check as the MCP tool.
"""

from __future__ import annotations

from typing import Annotated

import typer
from rich.markup import escape
from rich.table import Table
from vmware_policy import audited

from vmware_monitor.cli_base import (
    ConfigOption,
    TargetOption,
    audit,
    cli_errors,
    console,
    fail,
    get_connection,
)

migration_app = typer.Typer(help="Migration assessment (read-only).")

ScopeOption = Annotated[str, typer.Option("--scope", help="all | cluster | folder | vapp")]
ScopeValueOption = Annotated[
    str | None,
    typer.Option(
        "--scope-value", help="Cluster name, folder path (/Colocation), or vApp name/MoID"
    ),
]


def _print_summary(result: dict) -> None:
    summary = result.get("summary") or {}
    table = Table(title=f"Migration assessment — {escape(str(result.get('target')))}")
    table.add_column("Measure", style="cyan")
    table.add_column("Value", justify="right")
    for key, label in (
        ("vms_total", "VMs in scope"),
        ("ready", "ready"),
        ("unmeasured", "unmeasured"),
        ("blocked", "blocked"),
        ("attention", "with attention"),
        ("dependency_groups", "dependency groups"),
        ("wave_count", "waves"),
        ("coverage_gaps", "coverage gaps"),
    ):
        table.add_row(label, str(summary.get(key, 0)))
    console.print(table)


def _print_waves(result: dict) -> None:
    waves = (result.get("waves") or {}).get("items") or []
    if not waves:
        console.print("[yellow]No waves: the scope matched no VMs.[/]")
        return
    table = Table(title="Migration waves (advisory)")
    table.add_column("#", justify="right")
    table.add_column("VMs")
    table.add_column("Ready", justify="right")
    table.add_column("Unmeasured", justify="right")
    table.add_column("Blocked", justify="right")
    table.add_column("Oversized")
    table.add_column("Rationale")
    for wave in waves:
        table.add_row(
            str(wave["wave"]),
            escape(", ".join(wave["members"])),
            str(wave["ready"]),
            str(wave["unmeasured"]),
            str(wave["blocked"]),
            "yes" if wave["oversized"] else "no",
            escape(wave["rationale"]),
        )
    console.print(table)


def _print_gaps(result: dict) -> None:
    gaps = result.get("coverage_gaps") or []
    if not gaps:
        return
    table = Table(title=f"Coverage gaps ({len(gaps)})")
    table.add_column("Kind", style="yellow")
    table.add_column("Why it is unmeasured")
    for gap in gaps:
        table.add_row(escape(gap["kind"]), escape(gap["message"]))
    console.print(table)


def _print_notes(result: dict) -> None:
    for note in result.get("notes") or []:
        console.print(f"[dim]- {escape(note)}[/]")


@migration_app.command("assess")
@cli_errors
@audited("get_migration_assessment")
def assess_cmd(
    scope: ScopeOption = "all",
    scope_value: ScopeValueOption = None,
    details: Annotated[
        bool, typer.Option("--details", help="Show per-VM and dependency rows")
    ] = False,
    limit: Annotated[
        int | None, typer.Option("--limit", "-n", help="Max rows per detail table")
    ] = None,
    wave_limit: Annotated[int, typer.Option("--wave-limit", help="Max waves shown")] = 10,
    max_vms_per_wave: Annotated[
        int, typer.Option("--max-vms-per-wave", help="Advisory maximum per wave")
    ] = 25,
    destination: Annotated[
        str | None, typer.Option("--destination", help="Directory for HTML + CSV report")
    ] = None,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """Summarise migration readiness, blockers, L1 dependencies and advisory waves."""
    from vmware_monitor.ops.migration_assessment import get_migration_assessment
    from vmware_monitor.ops.migration_inventory import ScopeError

    si, _cfg, tgt = get_connection(target, config)
    try:
        result = get_migration_assessment(
            si,
            tgt,
            scope=scope,
            scope_value=scope_value,
            include_details=details,
            limit=limit,
            wave_limit=wave_limit,
            max_vms_per_wave=max_vms_per_wave,
            destination=destination,
        )
    except (ScopeError, ValueError) as exc:
        fail(str(exc))
        return
    audit.log_query(
        target=tgt, resource="migration_assessment", query_type="get_migration_assessment"
    )
    _print_summary(result)
    _print_waves(result)
    _print_gaps(result)
    if details:
        _print_vm_details(result)
    _print_notes(result)
    if result.get("report"):
        console.print("[green]Report written:[/]")
        for kind, path in result["report"]["files"].items():
            console.print(f"  {kind}: {path}", markup=False)


def _print_vm_details(result: dict) -> None:
    vms = (result.get("vms") or {}).get("items") or []
    if not vms:
        return
    table = Table(title="VM readiness")
    table.add_column("VM", style="cyan")
    table.add_column("Readiness")
    table.add_column("Cluster")
    table.add_column("Blockers")
    table.add_column("Unmeasured fields")
    for vm in vms:
        table.add_row(
            escape(vm["name"]),
            vm["readiness"],
            escape(vm.get("cluster") or "-"),
            escape(", ".join(vm.get("blocker_kinds") or []) or "-"),
            escape(", ".join(vm.get("unmeasured_fields") or []) or "-"),
        )
    console.print(table)


@migration_app.command("candidates")
@cli_errors
@audited("list_migration_candidates")
def candidates_cmd(
    scope: ScopeOption = "all",
    scope_value: ScopeValueOption = None,
    name: Annotated[
        str | None, typer.Option("--name", help="Case-insensitive VM name filter")
    ] = None,
    readiness: Annotated[
        str | None, typer.Option("--readiness", help="blocked | unmeasured | ready")
    ] = None,
    limit: Annotated[int, typer.Option("--limit", "-n", help="Max rows")] = 50,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """List per-VM migration readiness, blocked first."""
    from vmware_monitor.ops.migration_assessment import list_migration_candidates
    from vmware_monitor.ops.migration_inventory import ScopeError

    si, _cfg, tgt = get_connection(target, config)
    try:
        result = list_migration_candidates(
            si,
            tgt,
            scope=scope,
            scope_value=scope_value,
            name_filter=name,
            readiness=readiness,
            limit=limit,
        )
    except (ScopeError, ValueError) as exc:
        fail(str(exc))
        return
    audit.log_query(
        target=tgt, resource="migration_candidates", query_type="list_migration_candidates"
    )
    counts = result.get("counts") or {}
    console.print(
        f"[bold]{result['total']}[/] VM(s) in scope — ready {counts.get('ready', 0)}, "
        f"unmeasured {counts.get('unmeasured', 0)}, blocked {counts.get('blocked', 0)}"
    )
    if not result["items"]:
        console.print("[yellow]No VMs matched.[/]")
        return
    table = Table(title="Migration candidates")
    table.add_column("VM", style="cyan")
    table.add_column("Readiness")
    table.add_column("Cluster")
    table.add_column("Blockers")
    table.add_column("Unmeasured fields")
    for row in result["items"]:
        table.add_row(
            escape(row["name"]),
            row["readiness"],
            escape(row.get("cluster") or "-"),
            escape(", ".join(row.get("blocker_kinds") or []) or "-"),
            escape(", ".join(row.get("unmeasured_fields") or []) or "-"),
        )
    console.print(table)
    if result.get("truncated"):
        hint = result.get("hint") or "More rows exist; raise --limit."
        console.print(f"[dim]{escape(hint)}[/]")


def register(app: typer.Typer) -> None:
    """Attach the migration command group to the root CLI."""
    app.add_typer(migration_app, name="migration")
