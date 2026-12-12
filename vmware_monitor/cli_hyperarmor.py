"""Read-only HyperArmor summary CLI."""

import json
from functools import wraps
from pathlib import Path

import typer
from vmware_policy import audited, set_environment_resolver

from vmware_monitor.ops.hyperarmor import SummaryError, bind_console, fetch_summary


def _environment_for(target):
    from vmware_monitor.config import load_config
    from vmware_monitor.ops.hyperarmor import bound_console

    bound = bound_console()
    if bound is not None and target == bound["target"]:
        return bound["environment"]
    try:
        return load_config().environment_for(target)
    except (OSError, ValueError):
        return ""


def _safe_config(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ValueError:
            typer.echo("INVALID_CONFIGURATION", err=True)
            raise typer.Exit(1) from None

    return wrapper


def register(app):
    set_environment_resolver(_environment_for, skill="monitor")

    @app.command("hyperarmor-summary")
    @_safe_config
    @bind_console
    @audited("get_hyperarmor_deployment_summary")
    def hyperarmor_summary(
        target: str = typer.Option(..., "--target", help="Explicit configured Console alias"),
        config: Path | None = typer.Option(None, "--config"),
    ):
        """Read a stored deployment summary without contacting vCenter or ESXi."""
        try:
            result = fetch_summary(target, config)
        except SummaryError as exc:
            typer.echo(exc.code, err=True)
            raise typer.Exit(1) from None
        except (ValueError, OSError):
            typer.echo("INVALID_CONFIGURATION", err=True)
            raise typer.Exit(1) from None
        typer.echo(json.dumps(result, ensure_ascii=True))
