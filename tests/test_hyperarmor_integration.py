"""HyperArmor wiring: tool registration, policy roles, and failure boundaries.

SP-4's own tests cover the fixed transport and the pure projection. This file
covers the integration that the port adds to an already-released tree: the MCP
tool is registered once, the console alias is resolved as its own target (never
as the default vCenter), and unknown or malformed input fails closed without
starting HTTP.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from typer.testing import CliRunner

from vmware_monitor.cli import app
from vmware_monitor.config import load_config
from vmware_monitor.ops.hyperarmor import (
    SummaryError,
    bind_console,
    bound_console,
    fetch_summary,
    resolve_console,
)

runner = CliRunner()


def _config(tmp_path: Path, *, environment: str = "lab") -> Path:
    ca = tmp_path / "ca.pem"
    ca.write_text("synthetic CA placeholder", encoding="utf-8")
    p = tmp_path / "config.yaml"
    p.write_text(
        "hyperarmor_consoles:\n"
        "  lab:\n"
        "    url: https://console.example\n"
        f"    ca_file: {ca}\n"
        "    token_env: SYNTHETIC_TOKEN\n"
        f"    environment: {environment}\n"
        "targets:\n"
        "  - name: vc-prod\n"
        "    host: 10.0.0.1\n"
        "    username: admin@vsphere.local\n"
        "    type: vcenter\n"
        "    environment: production\n"
        "default_target: vc-prod\n",
        encoding="utf-8",
    )
    return p


@pytest.mark.unit
def test_tool_is_registered_and_read_only():
    from vmware_monitor.mcp_server.server import mcp

    tools = asyncio.run(mcp.list_tools())
    assert len(tools) == 36
    tool = next(t for t in tools if t.name == "get_hyperarmor_deployment_summary")
    assert getattr(tool.annotations, "readOnlyHint", None) is True
    assert getattr(tool.annotations, "destructiveHint", None) is False


@pytest.mark.unit
def test_cli_command_is_registered():
    result = runner.invoke(app, ["hyperarmor-summary", "--help"])
    assert result.exit_code == 0, result.output
    assert "--target" in result.output
    assert "--config" in result.output


@pytest.mark.unit
def test_bound_alias_is_its_own_policy_target(tmp_path, monkeypatch):
    """A console alias must resolve as itself, not as the default vCenter target."""
    from vmware_monitor import policy_roles
    from vmware_monitor.mcp_server import server as server_module

    p = _config(tmp_path)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    # Another test may already have built the connection manager, and the role
    # resolver deliberately reads that same object (review H-1). This test is
    # about the alias binding, not that cache, so start it from a fresh load.
    monkeypatch.setattr(server_module, "_conn_mgr", None)

    with pytest.raises(KeyError):
        policy_roles._target_name("lab")

    seen = {}

    @bind_console
    def call(target, config):
        seen["role_target"] = policy_roles._target_name(target)
        seen["config_env"] = load_config(config).environment_for(target)
        from vmware_monitor.mcp_server.server import _environment_for

        seen["server_env"] = _environment_for(target)
        from vmware_policy.environment import resolve_environment

        seen["policy_env"] = resolve_environment(target, skill="monitor")
        seen["other_target"] = policy_roles._target_name("vc-prod")
        seen["other_env"] = load_config(config).environment_for("vc-prod")
        return seen

    result = call("lab", p)
    assert result["role_target"] == "lab"
    assert result["config_env"] == result["server_env"] == "lab"
    assert result["policy_env"] == "lab"
    # The binding is scoped: another vCenter target keeps its own environment.
    assert result["other_target"] == "vc-prod"
    assert result["other_env"] == "production"
    # And it must not leak out of the call.
    assert bound_console() is None
    with pytest.raises(KeyError):
        policy_roles._target_name("lab")


@pytest.mark.unit
def test_unknown_alias_does_not_fall_back_to_default(tmp_path):
    p = _config(tmp_path)
    assert load_config(p).environment_for("unknown") == ""
    with pytest.raises(ValueError, match="not configured"):
        resolve_console("unknown", p)


@pytest.mark.unit
def test_alias_colliding_with_vsphere_target_fails_closed(tmp_path):
    p = _config(tmp_path)
    p.write_text(
        p.read_text(encoding="utf-8").replace("  - name: vc-prod", "  - name: lab"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="conflicts"):
        resolve_console("lab", p)


@pytest.mark.unit
def test_malformed_config_fails_closed_without_http(tmp_path, monkeypatch):
    from vmware_monitor.ops import hyperarmor as adapter

    p = _config(tmp_path)
    p.write_text("hyperarmor_consoles: [synthetic-secret\n", encoding="utf-8")
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    with pytest.raises(ValueError, match="configuration"):
        fetch_summary("lab", p)
    # A rejected bind must not leave a snapshot behind for the next call.
    assert bound_console() is None


@pytest.mark.unit
def test_mcp_bind_failure_returns_fixed_configuration_code(tmp_path, monkeypatch):
    from vmware_monitor.mcp_server import tools_hyperarmor

    p = _config(tmp_path)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    from mcp.server.fastmcp.exceptions import ToolError
    with pytest.raises(ToolError, match="^INVALID_CONFIGURATION$"):
        tools_hyperarmor.get_hyperarmor_deployment_summary("missing")


@pytest.mark.unit
def test_missing_token_fails_closed(tmp_path, monkeypatch):
    p = _config(tmp_path)
    monkeypatch.delenv("SYNTHETIC_TOKEN", raising=False)
    with pytest.raises(ValueError, match="credential"):
        fetch_summary("lab", p)


@pytest.mark.unit
def test_summary_error_is_a_fixed_code_not_raw_text():
    error = SummaryError("AUTHORIZATION_DENIED")
    assert isinstance(error, ValueError)
    assert error.code == "AUTHORIZATION_DENIED"
    assert str(error) == "AUTHORIZATION_DENIED"


@pytest.mark.unit
def test_unconfigured_console_is_a_native_mcp_error_frame(tmp_path):
    import os
    import subprocess
    import sys
    import textwrap

    code = textwrap.dedent("""
        import asyncio, os, sys
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        async def probe():
            params = StdioServerParameters(command=sys.executable,
                args=['-c', 'from vmware_monitor.mcp_server.server import main; main()'], env=dict(os.environ))
            async with stdio_client(params) as (r, w):
                async with ClientSession(r, w) as session:
                    await session.initialize()
                    result = await session.call_tool('get_hyperarmor_deployment_summary', {'target': 'missing'})
                    assert result.isError, 'configuration refusal was a success frame'
                    assert 'INVALID_CONFIGURATION' in str(result.content)
        asyncio.run(probe())
    """)
    env = dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path),
               OPS_HOME=str(tmp_path), VMWARE_MONITOR_CONFIG=str(tmp_path / 'absent.yaml'))
    result = subprocess.run([sys.executable, '-c', code], env=env,
                            capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert result.returncode == 0, result.stderr
