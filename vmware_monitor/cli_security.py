"""Explicit selected-object reads through the existing CLI Policy/audit boundary."""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Annotated

import typer
from pyVmomi import vmodl
from vmware_policy import audited, report_tool_failure

from vmware_monitor.cli_base import (
    ConfigOption,
    TargetOption,
    audit,
    cli_errors,
    console,
    get_connection,
)
from vmware_monitor.config import UnknownTargetError
from vmware_monitor.ops.security_access import (
    SecurityAccessError,
    connection_error_report,
    permission_exposure_report,
    validate_request,
)

security_app = typer.Typer(help="Selected-object permission and sourced exposure reports.")


def _unique_pairs(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate evidence key")
        result[key] = value
    return result


def _read_evidence(path: Path | None) -> dict | None:
    if path is None:
        return None
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 1024 * 1024:
            raise ValueError("unsupported file")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags), "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("not a regular evidence file")
            data = stream.read(1024 * 1024 + 1)
            after = os.fstat(stream.fileno())
            if len(data) > 1024 * 1024 or (before.st_size, before.st_mtime_ns) != (
                after.st_size,
                after.st_mtime_ns,
            ):
                raise ValueError("evidence file changed or exceeded input bound")
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_pairs)
        from vmware_monitor.ops.management_exposure import exposure_report

        exposure_report(value)
        return value
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        raise SecurityAccessError(
            "Cannot read endpoint evidence; use a regular version-1 JSON file."
        ) from exc


@security_app.command("access")
@cli_errors
@audited("get_permission_exposure_report", sensitive_params=["exposure_file"])
def access_cmd(
    entity_type: Annotated[str, typer.Option("--entity-type", help="Explicit managed entity type")],
    entity_id: Annotated[
        str, typer.Option("--entity-id", help="Stable MoID in the selected vCenter")
    ],
    privilege: Annotated[
        list[str] | None, typer.Option("--privilege", help="Repeat for selected privilege IDs")
    ] = None,
    target: TargetOption = None,
    config: ConfigOption = None,
    expected_vcenter_uuid: Annotated[str | None, typer.Option("--expected-vcenter-uuid")] = None,
    expected_subject: Annotated[str | None, typer.Option("--expected-subject")] = None,
    exposure_file: Annotated[
        Path | None,
        typer.Option("--exposure-file", help="Optional explicit local endpoint evidence"),
    ] = None,
    output_format: Annotated[str, typer.Option("--format", help="json or text")] = "json",
) -> None:
    """Read one vCenter object/current session; missing sources stay unknown."""
    try:
        if output_format not in ("json", "text"):
            raise SecurityAccessError("Use --format json or text.")
        selected = privilege if privilege is not None else ["System.View"]
        validate_request(
            entity_type=entity_type,
            entity_id=entity_id,
            privileges=selected,
            expected_vcenter_uuid=expected_vcenter_uuid,
            expected_subject=expected_subject,
        )
        evidence = _read_evidence(exposure_file)
    except SecurityAccessError as exc:
        message = str(exc)
        console.print_json(json.dumps({"error": message, "reason_code": "invalid_report_request"}))
        report_tool_failure(message)
        raise typer.Exit(2) from exc
    try:
        si, _, alias = get_connection(target, config)
    except (OSError, UnknownTargetError, vmodl.MethodFault) as exc:
        result = connection_error_report(exc, target)
        console.print_json(json.dumps(result))
        report_tool_failure(result["error"])
        raise typer.Exit(2) from exc
    result = permission_exposure_report(
        si,
        target=alias,
        entity_type=entity_type,
        entity_id=entity_id,
        privileges=selected,
        expected_vcenter_uuid=expected_vcenter_uuid,
        expected_subject=expected_subject,
        exposure_evidence=evidence,
    )
    audit.log_query(
        target=alias,
        resource="selected_object_permissions",
        query_type="get_permission_exposure_report",
    )
    if output_format == "json":
        console.print_json(json.dumps(result))
    else:
        console.print("Selected-object permission report; global exposure: unknown", markup=False)
        console.print(json.dumps(result, indent=2), markup=False)
    if "error" in result:
        report_tool_failure(result["error"])
        raise typer.Exit(2)


def register(app: typer.Typer) -> None:
    app.add_typer(security_app, name="security")
