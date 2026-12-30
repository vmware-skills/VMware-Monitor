"""CLI entry point for VMware Monitor (read-only).

This CLI contains ONLY read-only commands. No destructive operations exist:
- No power-on/off, reset, suspend
- No create, delete, reconfigure VM
- No snapshot-create, snapshot-revert, snapshot-delete
- No clone, migrate
- No destructive safety helpers (double-confirm, state-preview, param-validation)
"""

from __future__ import annotations

import sys as _sys
import signal
from pathlib import Path
from typing import Optional, Annotated

import typer
from rich.table import Table
from rich.markup import escape

from vmware_monitor import (
    cli_access,
    cli_migration,
    cli_observability,
    cli_security,
    cli_vsphere91,
)
from vmware_monitor.cli_base import (
    ConfigOption,
    TargetOption,
    console,
)
from vmware_monitor.cli_base import (
    audit as _audit,
)
from vmware_monitor.cli_base import (
    cli_errors as _cli_errors,
)
from vmware_monitor.cli_base import (
    get_connection as _get_connection,
)
from vmware_monitor.config import CONFIG_DIR
import sys
from vmware_policy import audited, cli_local


def _harden_console_encoding() -> None:
    """Never let one unrepresentable glyph kill a command.

    On a console whose encoding cannot carry the characters we print -- cp936 on
    the Chinese Windows boxes this family is tested on, or any ASCII locale --
    ``print`` raises ``UnicodeEncodeError`` and the whole command dies with a
    traceback. ``--help`` died that way in four repos. A mangled dash is a
    cosmetic loss; a dead ``--help`` is an outage, so the error handler is
    relaxed rather than the vocabulary narrowed.

    Best effort: ``reconfigure`` is absent when stdout has been replaced by a
    plain object (pytest capture, some MCP hosts), and losing the hardening
    there is not worth an exception at import.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            pass


_harden_console_encoding()

app = typer.Typer(
    name="vmware-monitor",
    help="VMware vCenter/ESXi read-only monitoring. No destructive operations.",
    no_args_is_help=True,
)

# Sub-commands (read-only only)
inventory_app = typer.Typer(help="Query vCenter/ESXi inventory (read-only).")
health_app = typer.Typer(help="Health checks: alarms, events, sensors, services (read-only).")
vm_app = typer.Typer(help="VM info and snapshot list (read-only).")
scan_app = typer.Typer(help="Log and alarm scanning (read-only).")
daemon_app = typer.Typer(help="Scanner daemon management.")

app.add_typer(inventory_app, name="inventory")
app.add_typer(health_app, name="health")
app.add_typer(vm_app, name="vm")
app.add_typer(scan_app, name="scan")
app.add_typer(daemon_app, name="daemon")

# Observability command groups (perf/capacity/infra/snapshots/activity).
cli_observability.register(app)

# vSphere 9.1 read command groups (memory tiering / vLCM patch / deployment size).
cli_vsphere91.register(app)
cli_access.register(app)
cli_security.register(app)
cli_migration.register(app)


# ─── Inventory ────────────────────────────────────────────────────────────────











from vmware_monitor._cli_inventory import register_callbacks as _register_cli_inventory

(
    inventory_vms,
    inventory_hosts,
    inventory_datastores,
    inventory_clusters,
    inventory_networks,
) = _register_cli_inventory(_sys.modules[__name__])


# ─── Health ───────────────────────────────────────────────────────────────────


@health_app.command("alarms")
@_cli_errors
@audited("get_alarms")
def health_alarms(target: TargetOption = None, config: ConfigOption = None) -> None:
    """Show active alarms."""
    from vmware_monitor.ops.health import get_active_alarms

    si, _, tgt = _get_connection(target, config)
    result = get_active_alarms(si)
    alarms = result["items"]
    _audit.log_query(target=tgt, resource="alarms", query_type="get_active_alarms")
    if not alarms:
        console.print("[green]No active alarms.[/]")
        return
    table = Table(title="Active Alarms")
    table.add_column("Severity")
    table.add_column("Alarm", style="cyan")
    table.add_column("Entity")
    table.add_column("Time")
    table.add_column("Acknowledged")
    table.add_column("Condition now")
    now_style = {"holds": "red", "cleared": "green", "unknown": "dim"}
    for a in alarms:
        sev_style = {"red": "red", "yellow": "yellow"}.get(a["severity"], "white")
        if a.get("acknowledged"):
            when = (a.get("acknowledged_at") or "")[:16]
            ack = f"{a.get('acknowledged_by') or 'yes'} {when}".strip()
        else:
            ack = "no"
        now = a.get("condition_now", "unknown")
        label = a.get("object_label")
        table.add_row(
            f"[{sev_style}]{a['severity']}[/]",
            a["alarm_name"],
            f"{label} (on {a['entity_name']})" if label else a["entity_name"],
            a["time"],
            ack,
            f"[{now_style.get(now, 'white')}]{now}[/]",
        )
    console.print(table)
    for a in alarms:
        if a.get("condition_now") == "cleared" and a.get("condition_note"):
            console.print(
                f"[green]{a['alarm_name']} on {a['entity_name']}:[/] {a['condition_note']}"
            )
    if result.get("stale_note"):
        console.print(f"[yellow]{result['stale_note']}[/]")


@health_app.command("events")
@_cli_errors
@audited("get_events")
def health_events(
    hours: Annotated[int, typer.Option(help="Lookback hours")] = 24,
    severity: Annotated[str, typer.Option(help="Min severity: info/warning/error")] = "warning",
    target: TargetOption = None,
    config: ConfigOption = None,
    start: Annotated[
        str | None, typer.Option("--start", help="Window start, ISO 8601 (no zone = UTC)")
    ] = None,
    end: Annotated[
        str | None, typer.Option("--end", help="Window end, ISO 8601; default now")
    ] = None,
    include_routine: Annotated[
        bool, typer.Option("--include-routine", help="List routine login/logout events too")
    ] = False,
) -> None:
    """Show recent events."""
    from vmware_monitor.ops import health as _health

    si, _, tgt = _get_connection(target, config)
    result = _health.get_recent_events(
        si, hours=hours, severity=severity, start=start, end=end, include_routine=include_routine
    )
    events = result["items"]
    _audit.log_query(target=tgt, resource="events", query_type="get_recent_events")
    note = result.get("classification_note")
    read_note = result.get("read_note")
    if read_note:
        console.print(f"[yellow]{read_note}[/]")
    if result.get("routine_note"):
        console.print(f"[dim]{result['routine_note']}[/]")
    window = result.get("window") or {}
    span = (
        f"{window.get('start', '')} → {window.get('end', '')}"
        if start is not None or end is not None
        else f"last {hours}h"
    )
    if not events:
        # Green only when the quiet is established. The window may also be quiet
        # because nothing in it could be ranked, and painting that green is how
        # this line came to announce calm over five real warnings.
        if note:
            console.print(f"[yellow]{note}[/]")
        else:
            console.print(f"[green]No events above '{severity}' in {span}.[/]")
        return
    table = Table(title=f"Events ({span}, >= {severity})")
    table.add_column("Severity")
    table.add_column("Time")
    table.add_column("Type", style="cyan")
    table.add_column("Object")
    table.add_column("Message")
    for e in events:
        style = {"critical": "red", "warning": "yellow", "unknown": "yellow"}.get(
            e["severity"], "white"
        )
        table.add_row(
            f"[{style}]{e['severity']}[/]", e["time"], e["event_type"], escape(e.get("entity_name") or "unknown"), escape(e["message"][:120])
        )
    console.print(table)
    if note:
        console.print(f"[yellow]{note}[/]")


@health_app.command("sensors")
@_cli_errors
@audited("get_host_sensors")
def health_sensors(target: TargetOption = None, config: ConfigOption = None) -> None:
    """Show hardware sensor status for all hosts."""
    from vmware_monitor.ops.health import get_host_hardware_status

    si, _, tgt = _get_connection(target, config)
    result = get_host_hardware_status(si)
    sensors = result["items"]
    _audit.log_query(target=tgt, resource="hardware_sensors", query_type="get_host_hardware_status")
    # Not green: "no sensor data" is not "hardware is fine", and the note says
    # why each host has none.
    note = result.get("sensors_note")
    if not sensors:
        console.print(f"[yellow]{note or 'No hardware sensor data: no connected host was read.'}[/]")
        return
    table = Table(title="Hardware Sensors")
    table.add_column("Host", style="cyan")
    table.add_column("Sensor")
    table.add_column("Type")
    table.add_column("Reading", justify="right")
    table.add_column("Status")
    for s in sensors:
        status_style = {"green": "green", "yellow": "yellow", "red": "red"}.get(
            s["status"], "white"
        )
        table.add_row(
            s["host"],
            s["sensor_name"],
            s["type"],
            f"{s['reading']} {s['unit']}",
            f"[{status_style}]{s['status']}[/]",
        )
    console.print(table)


@health_app.command("services")
@_cli_errors
@audited("get_host_services")
def health_services(
    host: Annotated[
        str | None,
        typer.Option("--host", help="Filter to a single host by exact name"),
    ] = None,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """Show host service status (running/policy)."""
    from vmware_monitor.ops.health import get_host_services

    si, _, tgt = _get_connection(target, config)
    services = get_host_services(si, host_name=host)["items"]
    _audit.log_query(target=tgt, resource="host_services", query_type="get_host_services")
    if not services:
        console.print("[yellow]No host services found.[/]")
        return
    table = Table(title="Host Services")
    table.add_column("Host", style="cyan")
    table.add_column("Service")
    table.add_column("Label")
    table.add_column("Running")
    table.add_column("Policy")
    for s in services:
        run_style = "green" if s["running"] else "red"
        table.add_row(
            s["host"],
            s["service"],
            s["label"],
            f"[{run_style}]{'yes' if s['running'] else 'no'}[/]",
            s["policy"],
        )
    console.print(table)


# ─── VM (read-only: info and snapshot-list only) ─────────────────────────────


@vm_app.command("info")
@_cli_errors
@audited("get_vm_info")
def vm_info(
    name: str,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """Show detailed info for a VM (read-only)."""
    from vmware_monitor.ops.vm_info import get_vm_info

    si, _, tgt = _get_connection(target, config)
    info = get_vm_info(si, name)
    _audit.log_query(target=tgt, resource=name, query_type="get_vm_info")
    for k, v in info.items():
        console.print(f"  [cyan]{k}:[/] {v}")


@vm_app.command("snapshot-list")
@_cli_errors
@audited("list_vm_snapshots")
def vm_snapshot_list(
    vm_name: str,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """List VM snapshots (read-only)."""
    from vmware_monitor.ops.vm_info import list_snapshots

    si, _, tgt = _get_connection(target, config)
    snaps = list_snapshots(si, vm_name)["items"]
    _audit.log_query(target=tgt, resource=vm_name, query_type="list_snapshots")
    if not snaps:
        console.print("[yellow]No snapshots found.[/]")
        return
    for s in snaps:
        prefix = "  " * s["level"]
        console.print(f"{prefix}[cyan]{s['name']}[/] ({s['created']}) - {s['description']}")


# ─── Scan ─────────────────────────────────────────────────────────────────────


@scan_app.command("now")
@_cli_errors
@audited("scan_now")
def scan_now(target: TargetOption = None, config: ConfigOption = None) -> None:
    """Run a one-time scan of alarms and events."""
    from rich.markup import escape

    from vmware_monitor.scanner.alarm_scanner import scan_alarms
    from vmware_monitor.scanner.log_scanner import scan_logs

    si, cfg, tgt = _get_connection(target, config)
    _audit.log_query(target=tgt, resource="scan", query_type="scan_now")
    console.print("[bold]Running scan...[/]")
    alarm_results = scan_alarms(si)
    log_results = scan_logs(si, cfg.scanner)
    total = len(alarm_results) + len(log_results)
    if total == 0:
        console.print("[green]All clear. No issues found.[/]")
    else:
        console.print(f"[yellow]Found {total} issue(s).[/]")
        for r in alarm_results + log_results:
            sev_style = {"critical": "red", "warning": "yellow"}.get(r["severity"], "white")
            # Messages carry [VSPHERE_*] boundary markers that Rich reads as markup;
            # unescaped, the first event the scan ever found crashed this command.
            console.print(f"  [{sev_style}][{r['severity'].upper()}][/] {escape(r['message'])}")


@scan_app.command("logs")
@_cli_errors
@audited("scan_host_logs")
def scan_logs_cmd(
    host: Annotated[
        str | None, typer.Option("--host", help="Exact ESXi host name (default: all)")
    ] = None,
    lines: Annotated[int, typer.Option("--lines", help="Recent lines per log to scan")] = 500,
    raw: Annotated[
        bool, typer.Option("--raw", help="One row per matching line, not grouped")
    ] = False,
    log_keys: Annotated[
        list[str] | None, typer.Option("--log-key", help="Diagnostic key; repeat to select logs")
    ] = None,
    target: TargetOption = None,
    config: ConfigOption = None,
) -> None:
    """Scan ESXi host logs (hostd/vmkernel/vpxa) for trouble, grouped by pattern."""
    from rich.markup import escape

    from vmware_monitor.scanner.log_scanner import scan_host_logs, validate_log_keys

    try:
        keys = validate_log_keys(log_keys)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="--log-key") from None
    si, _, tgt = _get_connection(target, config)
    result = scan_host_logs(si, host_name=host, lines=lines, group=not raw, log_keys=keys)
    _audit.log_query(target=tgt, resource="host_logs", query_type="scan_host_logs")
    sev_style = {"critical": "red", "warning": "yellow", "info": "dim"}
    items = result["items"]
    if raw:
        for r in items:
            style = sev_style.get(r["severity"], "white")
            # Log text carries [VSPHERE_HOST_LOG] markers that Rich reads as markup.
            console.print(f"[{style}]{r['severity']}[/] {escape(r['message'])}")
    elif items:
        title = f"Host log findings: {result['lines_matched']} lines in {len(items)} patterns"
        table = Table(title=title)
        for column in ("Count", "Severity", "Level", "Log", "Hosts", "Log time"):
            table.add_column(column)
        table.add_column("Sample", overflow="fold")
        for g in items:
            span = f"{g['first_seen'] or ''} → {g['last_seen'] or ''}" if g["first_seen"] else ""
            table.add_row(
                str(g["count"]),
                f"[{sev_style.get(g['severity'], 'white')}]{g['severity']}[/]",
                g["log_level"] or "",
                g["source"].removeprefix("host_log:"),
                ", ".join(g["hosts"]),
                span,
                escape(g["sample"]),
            )
        console.print(table)
    if not items:
        console.print(f"No matching lines in the last {lines} lines of each log.")
    for u in result.get("logs_unavailable", []):
        reason = escape(u["reason"])
        console.print(f"[yellow]Not read: {escape(u['host'])} {u['log']} — {reason}[/]")


# ─── Daemon ───────────────────────────────────────────────────────────────────


@daemon_app.command("start")
@_cli_errors
@cli_local("controls the local scanner daemon process")
def daemon_start(config: ConfigOption = None) -> None:
    """Start the scanner daemon."""
    from vmware_monitor.scanner.scheduler import start_scheduler

    console.print("[bold]Starting scanner daemon...[/]")
    start_scheduler(config)


@daemon_app.command("status")
@cli_local("controls the local scanner daemon process")
def daemon_status() -> None:
    """Check scanner daemon status."""
    import os as _os

    pid_file = CONFIG_DIR / "daemon.pid"
    if not pid_file.exists():
        console.print("[yellow]Daemon not running.[/]")
        return
    raw = pid_file.read_text(encoding="utf-8").strip()
    try:
        pid = int(raw)
    except ValueError:
        console.print(
            f"[yellow]Corrupt PID file ({raw!r}). Run 'vmware-monitor daemon stop' to clean up.[/]"
        )
        return
    try:
        _os.kill(pid, 0)  # Signal 0 = liveness probe only; sends nothing
        console.print(f"[green]Daemon running (PID: {pid})[/]")
    except ProcessLookupError:
        console.print(f"[yellow]Daemon not running (stale PID file, PID: {pid}).[/]")
    except PermissionError:
        # Process exists but is owned by another user
        console.print(f"[green]Daemon running (PID: {pid})[/]")


@daemon_app.command("stop")
@cli_local("controls the local scanner daemon process")
def daemon_stop() -> None:
    """Stop the scanner daemon."""
    import os as _os

    pid_file = CONFIG_DIR / "daemon.pid"
    if not pid_file.exists():
        console.print("[yellow]Daemon not running.[/]")
        return

    raw = pid_file.read_text(encoding="utf-8").strip()
    try:
        pid = int(raw)
    except ValueError:
        console.print(f"[yellow]Corrupt PID file ({raw!r}). Cleaning up.[/]")
        pid_file.unlink(missing_ok=True)
        return
    try:
        _os.kill(pid, signal.SIGTERM)
        console.print(f"[green]Daemon (PID: {pid}) stopped.[/]")
    except ProcessLookupError:
        console.print(f"[yellow]Daemon process (PID: {pid}) not found. Cleaning up.[/]")
    except OSError as e:
        console.print(f"[red]Failed to stop daemon: {e}[/]")
        return
    pid_file.unlink(missing_ok=True)


@app.command("init")
@audited("init")
def init_cmd(
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite an existing config without asking")
    ] = False,
    skip_test: Annotated[
        bool, typer.Option("--skip-test", help="Don't run a connection test after writing config")
    ] = False,
) -> None:
    """Interactive first-run setup: write config.yaml + .env, then verify."""
    from vmware_monitor.init_wizard import run_init

    raise typer.Exit(run_init(force=force, skip_test=skip_test))


@app.command("doctor")
@audited("doctor")
def doctor_cmd(
    skip_auth: Annotated[
        bool,
        typer.Option("--skip-auth", help="Skip vSphere authentication check (faster)"),
    ] = False,
) -> None:
    """Check environment, config, connectivity, and daemon status."""
    from vmware_monitor.doctor import run_doctor

    raise typer.Exit(run_doctor(skip_auth=skip_auth))


# ─── MCP Config Generator ────────────────────────────────────────────────────

mcp_config_app = typer.Typer(help="Generate MCP server config for local AI agents.")
app.add_typer(mcp_config_app, name="mcp-config")

_AGENT_TEMPLATES = {
    "goose": "goose.json",
    "cursor": "cursor.json",
    "claude-code": "claude-code.json",
    "continue": "continue.yaml",
    "vscode-copilot": "vscode-copilot.json",
    "localcowork": "localcowork.json",
    "mcp-agent": "mcp-agent.yaml",
}

_TEMPLATES_DIR = Path(__file__).parent.parent / "examples" / "mcp-configs"


@mcp_config_app.command("generate")
@cli_local("writes or lists local MCP client config files")
def mcp_config_generate(
    agent: Annotated[
        str,
        typer.Option(
            "--agent",
            "-a",
            help="Target agent: goose, cursor, claude-code, continue, vscode-copilot, localcowork, mcp-agent",
        ),
    ],
    install_path: Annotated[
        str | None,
        typer.Option("--path", help="Absolute path to VMware-Monitor install dir"),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="Write config to this file path"),
    ] = None,
) -> None:
    """Generate MCP server config for a local AI agent.

    Example:
        vmware-monitor mcp-config generate --agent goose
    """
    agent_lower = agent.lower()
    if agent_lower not in _AGENT_TEMPLATES:
        available = ", ".join(sorted(_AGENT_TEMPLATES.keys()))
        console.print(f"[red]Unknown agent '{agent}'. Available: {available}[/]")
        raise typer.Exit(1)

    template_file = _TEMPLATES_DIR / _AGENT_TEMPLATES[agent_lower]
    if not template_file.exists():
        console.print(f"[red]Template file not found: {template_file}[/]")
        raise typer.Exit(1)

    content = template_file.read_text(encoding="utf-8")

    if install_path:
        content = content.replace("/path/to/VMware-Monitor", str(Path(install_path).resolve()))
    else:
        pkg_dir = Path(__file__).parent.parent.resolve()
        if (pkg_dir / "pyproject.toml").exists():
            content = content.replace("/path/to/VMware-Monitor", str(pkg_dir))

    if output:
        output.write_text(content, encoding="utf-8")
        console.print(f"[green]Config written to: {output}[/]")
    else:
        console.print(content)


@mcp_config_app.command("list")
@cli_local("writes or lists local MCP client config files")
def mcp_config_list() -> None:
    """List all supported agents."""
    table = Table(title="Supported Agents")
    table.add_column("Agent", style="cyan")
    table.add_column("Template File")
    for agent_name, template in sorted(_AGENT_TEMPLATES.items()):
        table.add_row(agent_name, template)
    console.print(table)


@app.command("mcp")
@cli_local("starts the MCP server; its tools audit themselves")
def mcp_cmd(
    expose: Optional[str] = typer.Option(
        None,
        "--expose",
        help="Which tools to offer: all (default) or read. Limits what clients see; "
        "not authorization: the account's permissions still decide.",
    ),
    allow_write: Optional[str] = typer.Option(
        None,
        "--allow-write",
        help="With --expose read: comma-separated write tools to offer as well.",
    ),
    transport: Optional[str] = typer.Option(
        None,
        "--transport",
        help="stdio (default), https, or http (loopback only, behind a TLS reverse proxy). "
        "https/http need a token: 'vmware-audit token create NAME'.",
    ),
    host: Optional[str] = typer.Option(None, "--host", help="Bind address (default 127.0.0.1)."),
    port: Optional[int] = typer.Option(None, "--port", help="Port (default 8443)."),
    cert: Optional[str] = typer.Option(None, "--cert", help="TLS certificate (PEM) for https."),
    key: Optional[str] = typer.Option(None, "--key", help="TLS private key (PEM) for https."),
    public_name: Optional[str] = typer.Option(
        None,
        "--public-name",
        help="Host names clients use, comma-separated; other Host/Origin values are refused.",
    ),
    token_file: Optional[str] = typer.Option(
        None, "--token-file", help="Token hash file (default $OPS_HOME/mcp-tokens)."
    ),
    deployment_evidence: Optional[str] = typer.Option(
        None, "--deployment-evidence",
        help="Export this startup's safe pre-bind evidence to a new local file; "
        "rereads are historical observations, not current verification.",
    ),
) -> None:
    """Start the MCP server (stdio by default; --transport https serves the network).

    Single-command entry point for MCP clients (Claude Desktop, Cursor, etc.):
        vmware-monitor mcp

    Equivalent to the legacy `vmware-monitor-mcp` console script for stdio (the console script takes no flags).
    """
    import sys

    if sys.version_info < (3, 10):
        msg = (
            f"ERROR: vmware-monitor MCP server requires Python >= 3.10 "
            f"(got {sys.version_info.major}.{sys.version_info.minor}).\n"
            f"Interpreter: {sys.executable}\n"
            "Fix: uv python install 3.12 && "
            "uv tool install --python 3.12 --force vmware-monitor"
        )
        typer.echo(msg, err=True)
        raise typer.Exit(2)

    from vmware_monitor.mcp_server.server import main as _mcp_main

    _mcp_main(
        expose=expose, allow_write=allow_write, transport=transport, host=host, port=port,
        cert=cert, key=key, public_name=public_name, token_file=token_file,
        **({"deployment_evidence": deployment_evidence}
           if deployment_evidence is not None else {}),
    )


# Read-only HyperArmor summary command. Imported last so the command is
# registered after the rest of the CLI tree is fully defined.
from vmware_monitor.cli_hyperarmor import register as _register_hyperarmor  # noqa: E402

_register_hyperarmor(app)


if __name__ == "__main__":
    app()
