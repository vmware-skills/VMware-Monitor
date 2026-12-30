"""Real CLI/SDK/Policy audit boundaries for the additive object report."""

import asyncio
import json
from types import SimpleNamespace

import pytest
import yaml
from mcp.shared.memory import create_connected_server_and_client_session
from typer.testing import CliRunner
from vmware_policy.audit import get_engine, reset_engine
from vmware_policy.policy import reset_policy_engine

from tests.test_security_access import PRIV, Platform
from vmware_monitor import cli, cli_security
from vmware_monitor.mcp_server import server

TOOL = "get_permission_exposure_report"
ARGS = [
    "security",
    "access",
    "--target",
    "vc-fixture",
    "--entity-type",
    "VirtualMachine",
    "--entity-id",
    "vm-42",
    "--privilege",
    PRIV,
    "--format",
    "json",
]


@pytest.fixture
def wired(monkeypatch, tmp_path):
    root = tmp_path / "ops"
    root.mkdir()
    cfg = tmp_path / "config.yaml"
    cfg.write_text(
        "targets:\n - name: vc-fixture\n   host: fixture.invalid\n"
        "   username: operator\n   type: vcenter\n"
    )
    monkeypatch.setenv("OPS_HOME", str(root))
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(cfg))
    monkeypatch.delenv("VMWARE_POLICY_DISABLED", raising=False)
    reset_engine()
    reset_policy_engine()
    # The real service's configure() installs this handler before serving stdio.
    # Copy the mutable handler table so this fixture restores its original state.
    from vmware_policy.frame import install

    lowlevel = server.mcp._mcp_server
    monkeypatch.setattr(lowlevel, "request_handlers", dict(lowlevel.request_handlers))
    install(server.mcp)
    platform = Platform()
    calls = []

    def connect(*args, **kwargs):
        calls.append("connect")
        return platform, None, "vc-fixture"

    monkeypatch.setattr(cli_security, "get_connection", connect)
    monkeypatch.setattr(server, "_get_connection", lambda target=None: connect()[0])
    monkeypatch.setattr(
        server,
        "_get_target_config",
        lambda target=None: SimpleNamespace(name="vc-fixture", type="vcenter"),
    )
    yield platform, calls, root
    reset_engine()
    reset_policy_engine()


def rows():
    return get_engine().query(tool=TOOL, limit=20)


def test_cli_object_report_and_one_ok_audit(wired):
    _, calls, _ = wired
    result = CliRunner().invoke(cli.app, ARGS)
    assert result.exit_code == 0, result.output
    value = json.loads(result.stdout)
    assert value["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert calls == ["connect"]
    assert len(rows()) == 1 and rows()[0]["status"] == "ok"
    assert rows()[0]["surface"] == "cli"


def test_cli_invalid_session_unknown_nonzero_and_error_audit(wired):
    platform, _, _ = wired
    platform.active = [False]
    result = CliRunner().invoke(cli.app, ARGS)
    assert result.exit_code == 2
    value = json.loads(result.stdout)
    assert value["reason_code"] == "session_not_active"
    assert "Traceback" not in result.output
    assert len(rows()) == 1 and rows()[0]["status"] == "error"


def test_cli_policy_denial_precedes_connection(wired):
    _, calls, root = wired
    (root / "rules.yaml").write_text(
        yaml.safe_dump(
            {"deny": [{"name": "object-stop", "operations": [TOOL], "reason": "fixture stop"}]}
        )
    )
    reset_policy_engine()
    result = CliRunner().invoke(cli.app, ARGS)
    assert result.exit_code == 1 and "Denied by policy" in result.output
    assert calls == []
    assert len(rows()) == 1 and rows()[0]["status"] == "denied"


def test_cli_bad_entity_is_friendly_and_zero_backend(wired):
    _, calls, _ = wired
    args = list(ARGS)
    args[args.index("vm-42")] = "password=PRIVATE-SENTINEL"
    result = CliRunner().invoke(cli.app, args)
    assert result.exit_code == 2
    assert "PRIVATE-SENTINEL" not in result.output and "Traceback" not in result.output
    assert calls == []


def test_actual_mcp_success_frame_preserves_negative_permission(wired):
    async def invoke():
        async with create_connected_server_and_client_session(server.mcp) as client:
            return await client.call_tool(
                TOOL,
                {
                    "target": "vc-fixture",
                    "entity_type": "VirtualMachine",
                    "entity_id": "vm-42",
                    "privileges": [PRIV],
                },
            )

    result = asyncio.run(invoke())
    assert result.isError is False
    value = result.structuredContent or json.loads(result.content[0].text)
    assert value["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert len(rows()) == 1 and rows()[0]["status"] == "ok"


def test_actual_mcp_invalid_session_is_error_frame_and_error_audit(wired):
    platform, _, _ = wired
    platform.active = [False]

    async def invoke():
        async with create_connected_server_and_client_session(server.mcp) as client:
            return await client.call_tool(
                TOOL,
                {
                    "target": "vc-fixture",
                    "entity_type": "VirtualMachine",
                    "entity_id": "vm-42",
                    "privileges": [PRIV],
                },
            )

    result = asyncio.run(invoke())
    assert result.isError is True
    assert "SESSION-PRIVATE-SENTINEL" not in result.model_dump_json()
    assert len(rows()) == 1 and rows()[0]["status"] == "error"


def test_duplicate_source_keys_are_refused_before_connection(wired, tmp_path):
    _, calls, _ = wired
    path = tmp_path / "source.json"
    path.write_text('{"schema_version":1,"endpoint_alias":"wrong","endpoint_alias":"vc-fixture"}')
    result = CliRunner().invoke(cli.app, ARGS + ["--exposure-file", str(path)])
    assert result.exit_code == 2
    assert calls == []


def test_actual_mcp_policy_denial_is_zero_backend_and_unique_audit(wired):
    _, calls, root = wired
    (root / "rules.yaml").write_text(
        yaml.safe_dump(
            {"deny": [{"name": "sdk-object-stop", "operations": [TOOL], "reason": "fixture stop"}]}
        )
    )
    reset_policy_engine()

    async def invoke():
        async with create_connected_server_and_client_session(server.mcp) as client:
            return await client.call_tool(
                TOOL,
                {
                    "target": "vc-fixture",
                    "entity_type": "VirtualMachine",
                    "entity_id": "vm-42",
                    "privileges": [PRIV],
                },
            )

    result = asyncio.run(invoke())
    assert result.isError is True
    assert calls == []
    assert len(rows()) == 1 and rows()[0]["status"] == "denied"


def test_connection_error_text_is_not_echoed_on_either_entry(wired, monkeypatch):
    def unavailable(*args, **kwargs):
        from vmware_monitor.config import ConfigError

        raise ConfigError("password=CONNECTION-PRIVATE-SENTINEL")

    monkeypatch.setattr(cli_security, "get_connection", unavailable)
    monkeypatch.setattr(server, "_get_connection", unavailable)
    result = CliRunner().invoke(cli.app, ARGS)
    assert "CONNECTION-PRIVATE-SENTINEL" not in result.output
    assert result.exit_code == 2

    async def invoke():
        async with create_connected_server_and_client_session(server.mcp) as client:
            return await client.call_tool(
                TOOL,
                {
                    "target": "vc-fixture",
                    "entity_type": "VirtualMachine",
                    "entity_id": "vm-42",
                    "privileges": [PRIV],
                },
            )

    frame = asyncio.run(invoke())
    assert frame.isError is True
    assert "CONNECTION-PRIVATE-SENTINEL" not in frame.model_dump_json()
    assert len(rows()) == 2 and all(row["status"] == "error" for row in rows())


def test_mcp_connection_error_text_is_fixed(wired, monkeypatch):
    def unavailable(*args, **kwargs):
        from vmware_monitor.config import ConfigError

        raise ConfigError("password=CONNECTION-PRIVATE-SENTINEL")

    monkeypatch.setattr(server, "_get_connection", unavailable)

    async def invoke():
        async with create_connected_server_and_client_session(server.mcp) as client:
            return await client.call_tool(
                TOOL,
                {
                    "target": "vc-fixture",
                    "entity_type": "VirtualMachine",
                    "entity_id": "vm-42",
                    "privileges": [PRIV],
                },
            )

    frame = asyncio.run(invoke())
    assert "CONNECTION-PRIVATE-SENTINEL" not in frame.model_dump_json()
    assert frame.isError is True
    assert len(rows()) == 1 and rows()[0]["status"] == "error"


def test_mcp_input_schema_describes_each_selected_scope_field():
    fields = server.mcp._tool_manager._tools[TOOL].parameters["properties"]
    assert all(value.get("description") for value in fields.values())


@pytest.mark.parametrize("surface", ["cli", "mcp"])
def test_long_subject_identity_survives_actual_entry_frames(wired, surface):
    platform, _, _ = wired
    bindings = []
    for user in ["u" * 210 + "A", "u" * 210 + "B"]:
        platform.session.userName = user
        platform.manager.SessionIsActive = lambda **kwargs: True
        if surface == "cli":
            result = CliRunner().invoke(cli.app, ARGS + ["--expected-subject", user])
            assert result.exit_code == 0
            value = json.loads(result.stdout)
        else:

            async def invoke():
                async with create_connected_server_and_client_session(server.mcp) as client:
                    return await client.call_tool(
                        TOOL,
                        {
                            "target": "vc-fixture",
                            "entity_type": "VirtualMachine",
                            "entity_id": "vm-42",
                            "privileges": [PRIV],
                            "expected_subject": user,
                        },
                    )

            frame = asyncio.run(invoke())
            assert frame.isError is False
            value = frame.structuredContent or json.loads(frame.content[0].text)
        assert value["effective_access"]["status"] == "observed"
        assert value["binding"]["subject_identity"]["scheme"] == "vcenter-uuid-userName-sha256-v1"
        bindings.append(value["binding"])
    assert bindings[0]["subject"] == bindings[1]["subject"]
    assert bindings[0]["subject_identity"] != bindings[1]["subject_identity"]
    assert len(rows()) == 2 and all(row["status"] == "ok" for row in rows())
