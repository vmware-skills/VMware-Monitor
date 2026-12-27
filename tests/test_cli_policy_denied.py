"""Policy refusals must reach the real CLI without a traceback or a second audit."""

from __future__ import annotations

import json

import pytest
import typer
import yaml
from typer.testing import CliRunner
from vmware_policy.audit import get_engine, reset_engine
from vmware_policy.policy import reset_policy_engine

from vmware_monitor import cli, cli_base
from vmware_monitor.ops import inventory

runner = CliRunner()


@pytest.fixture
def local_cli(monkeypatch, tmp_path):
    """Use real Policy/SQLite and replace only the remote backend."""
    ops_home = tmp_path / "ops"
    ops_home.mkdir(mode=0o700)
    monkeypatch.setenv("OPS_HOME", str(ops_home))
    monkeypatch.delenv("VMWARE_POLICY_DISABLED", raising=False)
    config = tmp_path / "config.yaml"
    config.write_text(
        "targets:\n  - name: fixture\n    host: fixture.invalid\n"
        "    username: fixture\n    type: vcenter\n    environment: fixture\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(config))
    reset_engine()
    reset_policy_engine()
    calls = []

    def connect(target=None, config_path=None):
        calls.append(("connect", target))
        return object(), None, "fixture"

    def clusters(si):
        calls.append(("list_clusters",))
        return {
            "items": [
                {"name": "fixture-cluster", "host_count": 1, "drs_enabled": True,
                 "ha_enabled": True}
            ],
            "returned": 1, "total": 1, "limit": None, "truncated": False,
        }

    monkeypatch.setattr(cli, "_get_connection", connect)
    monkeypatch.setattr(inventory, "list_clusters", clusters)
    try:
        yield ops_home, config, calls
    finally:
        reset_engine()
        reset_policy_engine()


def _deny(ops_home, rule, reason):
    (ops_home / "rules.yaml").write_text(
        yaml.safe_dump(
            {"deny": [{"name": rule, "operations": ["list_all_clusters"], "reason": reason}]}
        ),
        encoding="utf-8",
    )


def _invoke(config):
    return runner.invoke(
        cli.app, ["inventory", "clusters", "--target", "fixture", "--config", str(config)]
    )


def _assert_single_denial(result, calls):
    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert "Denied by policy:" in result.output
    assert "traceback" not in result.output.lower()
    assert calls == []
    rows = get_engine().query(limit=10)
    assert len(rows) == 1
    assert rows[0]["skill"] == "monitor"
    assert rows[0]["tool"] == "list_all_clusters"
    assert rows[0]["surface"] == "cli"
    assert rows[0]["status"] == "denied"
    assert json.loads(rows[0]["params"])["target"] == "fixture"
    return rows[0]


@pytest.mark.parametrize("rule", ["fixture-policy-deny", ""])
def test_real_cli_policy_denial_is_friendly_and_audited_once(local_cli, rule):
    ops_home, config, calls = local_cli
    _deny(ops_home, rule, "This inventory read is paused.")
    result = _invoke(config)
    row = _assert_single_denial(result, calls)
    assert "This inventory read is paused." in result.output
    assert json.loads(row["result"]) == {
        "error": "This inventory read is paused.", "rule": rule,
    }
    if rule:
        assert f"(rule: {rule})" in result.output
    else:
        assert "(rule:" not in result.output


def test_real_cli_success_still_calls_backend_and_audits_ok(local_cli):
    ops_home, config, calls = local_cli
    (ops_home / "rules.yaml").write_text("deny: []\n", encoding="utf-8")
    result = _invoke(config)
    assert result.exit_code == 0, result.output
    assert "fixture-cluster" in result.output
    assert calls == [("connect", "fixture"), ("list_clusters",)]
    rows = get_engine().query(limit=10)
    assert len(rows) == 1
    assert rows[0]["status"] == "ok" and rows[0]["surface"] == "cli"


def test_policy_reason_and_rule_are_literal_sanitized_rich_text(local_cli):
    ops_home, config, calls = local_cli
    _deny(ops_home, "rule[/not-open]\x07", "Stop [bold]literal[/bold]\u202e")
    result = _invoke(config)
    _assert_single_denial(result, calls)
    assert "Stop [bold]literal[/bold]" in result.output
    assert "rule[/not-open]" in result.output
    assert "\x07" not in result.output and "\u202e" not in result.output


def test_credential_shaped_policy_fields_are_redacted(local_cli):
    ops_home, config, calls = local_cli
    _deny(ops_home, "rule-token=RULE_SECRET_SENTINEL", "Paused password=REASON_SECRET_SENTINEL")
    result = _invoke(config)
    row = _assert_single_denial(result, calls)
    assert "RULE_SECRET_SENTINEL" not in result.output
    assert "REASON_SECRET_SENTINEL" not in result.output
    assert "rule-token=***" in result.output and "password=***" in result.output
    assert "SECRET_SENTINEL" not in row["result"]


def test_policy_fields_stay_bounded(local_cli):
    ops_home, config, calls = local_cli
    _deny(ops_home, "w" * 1000 + "RULE_TAIL", "q" * 1000 + "REASON_TAIL")
    result = _invoke(config)
    _assert_single_denial(result, calls)
    compact = "".join(result.output.split())
    assert compact.count("q") == 300
    assert compact.count("w") == 200
    assert "RULE_TAIL" not in result.output and "REASON_TAIL" not in result.output


@pytest.mark.parametrize("error_type", [RuntimeError, TypeError, ValueError, AssertionError])
def test_unknown_exceptions_still_propagate(error_type):
    error = error_type("unexpected implementation defect")

    @cli_base.cli_errors
    def command():
        raise error

    with pytest.raises(error_type) as caught:
        command()
    assert caught.value is error


@pytest.mark.parametrize("error", [typer.Exit(7), typer.Abort()])
def test_typer_control_flow_still_propagates(error):
    @cli_base.cli_errors
    def command():
        raise error

    with pytest.raises(type(error)) as caught:
        command()
    assert caught.value is error


@pytest.mark.parametrize("rule,reason", [(None, None), (0, 0), (123, 456)])
def test_existing_non_string_policy_fields_still_render(local_cli, rule, reason):
    ops_home, config, calls = local_cli
    _deny(ops_home, rule, reason)
    result = _invoke(config)
    _assert_single_denial(result, calls)
    if rule is not None:
        assert f"(rule: {rule})" in result.output
    if reason is not None:
        assert str(reason) in result.output
