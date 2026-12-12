"""CLI wiring for the read-only migration commands.

The ops modules are tested separately; here the point is that the Typer group
is registered, a bad scope exits 1 with a teaching line instead of a traceback,
and a successful assessment reaches the renderer.
"""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from vmware_monitor import cli_migration
from vmware_monitor.cli import app
from vmware_monitor.ops import migration_assessment

runner = CliRunner()


@pytest.mark.unit
def test_migration_commands_are_registered():
    result = runner.invoke(app, ["migration", "--help"])
    assert result.exit_code == 0
    assert "assess" in result.output
    assert "candidates" in result.output


@pytest.mark.unit
def test_unknown_scope_exits_one_without_a_traceback(monkeypatch):
    monkeypatch.setattr(
        cli_migration, "get_connection", lambda target, config: (object(), None, "vc-1")
    )
    result = runner.invoke(app, ["migration", "assess", "--scope", "tag"])
    assert result.exit_code == 1
    assert "Unknown scope" in result.output
    assert "Traceback" not in result.output


@pytest.mark.unit
def test_assess_prints_summary_waves_and_gaps(monkeypatch):
    monkeypatch.setattr(
        cli_migration, "get_connection", lambda target, config: (object(), None, "vc-1")
    )
    fake = {
        "target": "vc-1",
        "summary": {
            "vms_total": 2,
            "ready": 1,
            "unmeasured": 1,
            "blocked": 0,
            "attention": 0,
            "dependency_groups": 0,
            "wave_count": 1,
            "coverage_gaps": 1,
        },
        "waves": {"items": []},
        "coverage_gaps": [
            {"kind": "l2_network_traffic", "message": "No L2 traffic was observed.", "affected": 2}
        ],
        "notes": ["Read-only assessment: no migration is executed."],
        "vms": None,
    }
    monkeypatch.setattr(migration_assessment, "get_migration_assessment", lambda *a, **k: fake)

    result = runner.invoke(app, ["migration", "assess"])
    assert result.exit_code == 0
    assert "Migration assessment — vc-1" in result.output
    assert "l2_network_traffic" in result.output
    assert "no migration is executed" in result.output


@pytest.mark.parametrize("command", ["assess", "candidates"])
def test_migration_cli_prints_external_names_literally(monkeypatch, command):
    monkeypatch.setattr(cli_migration, "get_connection", lambda *a: (object(), None, "vc"))
    name = "db[red][/]"
    row = {"name": name, "readiness": "ready", "cluster": "cluster[blue]"}
    monkeypatch.setattr(migration_assessment, "get_migration_assessment", lambda *a, **k: {
        "target": "vc", "vms": {"items": [row]}, "notes": ["note[/bad]"],
    })
    monkeypatch.setattr(migration_assessment, "list_migration_candidates", lambda *a, **k: {
        "total": 1, "items": [row],
    })
    args = ["migration", command] + (["--details"] if command == "assess" else [])
    result = runner.invoke(app, args, env={"COLUMNS": "160"})
    assert result.exit_code == 0, result.output
    assert name in result.output
    assert row["cluster"] in result.output
    if command == "assess":
        assert "note[/bad]" in result.output
