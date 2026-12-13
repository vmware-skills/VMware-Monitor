import json
import ssl

import httpx
import pytest

from tests.test_hyperarmor_projection import example
from vmware_monitor.ops.hyperarmor import fetch_summary


def configure(tmp_path, monkeypatch):
    ca = ssl.get_default_verify_paths().cafile
    if not ca:
        pytest.skip("system test CA unavailable")
    p = tmp_path / "config.yaml"
    p.write_text(
        "hyperarmor_consoles:\n"
        "  lab:\n"
        "    url: https://console.example\n"
        f"    ca_file: {ca}\n"
        "    token_env: SYNTHETIC_TOKEN\n"
        "    environment: lab\n"
        "targets: []\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("SYNTHETIC_TOKEN", "synthetic-secret")
    return p


def test_fixed_get_and_minimized_output(tmp_path, monkeypatch):
    p = configure(tmp_path, monkeypatch)
    requests = []

    def handler(req):
        requests.append(req)
        return httpx.Response(200, headers={"content-type": "application/json"}, json=example())

    result = fetch_summary("lab", p, transport=httpx.MockTransport(handler))
    assert len(requests) == 1 and requests[0].method == "GET"
    assert requests[0].url.path == "/api/v1/deployment/summary"
    assert "synthetic-secret" not in json.dumps(result) and "private-canary" not in json.dumps(
        result
    )


def test_forbidden_never_redirects_or_retries(tmp_path, monkeypatch):
    p = configure(tmp_path, monkeypatch)
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(403, text="synthetic-secret")

    with pytest.raises(ValueError, match="AUTHORIZATION_DENIED") as error:
        fetch_summary("lab", p, transport=httpx.MockTransport(handler))
    assert len(calls) == 1 and "synthetic-secret" not in str(error.value)


def test_snapshot_stays_bound_across_config_update(tmp_path, monkeypatch):
    from vmware_monitor.config import load_config
    from vmware_monitor.ops.hyperarmor import bind_console

    p = configure(tmp_path, monkeypatch)
    seen = []

    @bind_console
    def call(target, config):
        seen.append(load_config(config).environment_for(target))
        p.write_text(
            p.read_text(encoding="utf-8")
            .replace("console.example", "changed.example")
            .replace("environment: lab", "environment: newlab"),
            encoding="utf-8",
        )
        seen.append(load_config(config).environment_for(target))
        return fetch_summary(
            target,
            config,
            transport=httpx.MockTransport(
                lambda req: httpx.Response(
                    200, headers={"content-type": "application/json"}, json=example(), request=req
                )
            ),
        )

    call("lab", p)
    assert seen == ["lab", "lab"]
    assert load_config(p).environment_for(None) == ""


def test_cli_policy_deny_precedes_http(tmp_path, monkeypatch):
    import vmware_policy.cli_guard as guard_module
    from typer.testing import CliRunner
    from vmware_policy.environment import resolve_environment
    from vmware_policy.policy import PolicyDenied, PolicyResult

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app

    p = configure(tmp_path, monkeypatch)
    called = []

    def deny(skill, tool, params, *, risk_level, target):
        called.append((target, resolve_environment(target, skill=skill)))
        raise PolicyDenied(PolicyResult(False, "deny", "denied"))

    monkeypatch.setattr(guard_module, "guard", deny)
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    result = CliRunner().invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
    assert result.exit_code != 0
    assert called == [("lab", "lab")]


def test_mcp_policy_deny_precedes_http(tmp_path, monkeypatch):
    import vmware_policy.decorators as decorators
    from vmware_policy.environment import resolve_environment
    from vmware_policy.policy import PolicyDenied, PolicyResult

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    called = []

    def deny(skill, tool, params, *, risk_level, target):
        called.append((target, resolve_environment(target, skill=skill)))
        raise PolicyDenied(PolicyResult(False, "deny", "denied"))

    monkeypatch.setattr(decorators, "guard", deny)
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    assert "error" in get_hyperarmor_deployment_summary("lab")
    assert called == [("lab", "lab")]


def test_real_policy_both_entrypoints_deny_then_allow(tmp_path, monkeypatch):
    import importlib

    from typer.testing import CliRunner
    from vmware_policy.policy import PolicyEngine

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    guard_module = importlib.import_module("vmware_policy.guard")
    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    rules = tmp_path / "rules.yaml"
    rules.write_text(
        "deny:\n"
        "  - name: no-lab\n"
        '    operations: ["get_hyperarmor_deployment_summary"]\n'
        '    environments: ["lab"]\n'
        "    reason: denied\n",
        encoding="utf-8",
    )
    engine = PolicyEngine(rules_path=rules)
    monkeypatch.setattr(guard_module, "get_policy_engine", lambda: engine)
    requests = []
    original_client = httpx.Client

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(
            lambda req: (
                requests.append(req),
                httpx.Response(200, headers={"content-type": "application/json"}, json=example()),
            )[1]
        )
        return original_client(**kwargs)

    monkeypatch.setattr(adapter.httpx, "Client", client)
    result = CliRunner().invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
    assert result.exit_code != 0 and requests == []
    assert "error" in get_hyperarmor_deployment_summary("lab")
    assert requests == []
    rules.write_text("deny: []\n", encoding="utf-8")
    engine = PolicyEngine(rules_path=rules)
    result = CliRunner().invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
    assert result.exit_code == 0, result.output
    assert len(requests) == 1 and requests[0].url.host == "console.example"
    get_hyperarmor_deployment_summary("lab")
    assert len(requests) == 2 and requests[1].url.host == "console.example"


def test_next_call_uses_updated_url_and_snapshot_is_stable(tmp_path, monkeypatch):
    import importlib

    from typer.testing import CliRunner
    from vmware_policy.policy import PolicyEngine

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app

    guard_module = importlib.import_module("vmware_policy.guard")
    p = configure(tmp_path, monkeypatch)
    rules = tmp_path / "rules.yaml"
    rules.write_text("deny: []\n", encoding="utf-8")
    engine = PolicyEngine(rules_path=rules)
    monkeypatch.setattr(guard_module, "get_policy_engine", lambda: engine)
    original_check = engine.check_allowed
    first = [True]

    def mutate(*args, **kwargs):
        result = original_check(*args, **kwargs)
        if first[0]:
            first[0] = False
            p.write_text(
                p.read_text(encoding="utf-8")
                .replace("console.example", "changed.example")
                .replace("environment: lab", "environment: next"),
                encoding="utf-8",
            )
        return result

    monkeypatch.setattr(engine, "check_allowed", mutate)
    seen = []
    original_client = httpx.Client

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(
            lambda req: (
                seen.append(req.url.host),
                httpx.Response(200, headers={"content-type": "application/json"}, json=example()),
            )[1]
        )
        return original_client(**kwargs)

    monkeypatch.setattr(adapter.httpx, "Client", client)
    for _ in range(2):
        result = CliRunner().invoke(
            app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)]
        )
        assert result.exit_code == 0, result.output
    assert seen == ["console.example", "changed.example"]


def test_mcp_snapshot_binds_url_ca_and_environment(tmp_path, monkeypatch):
    import importlib
    from pathlib import Path

    from vmware_policy.policy import PolicyEngine

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    guard_module = importlib.import_module("vmware_policy.guard")
    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    old_ca = ssl.get_default_verify_paths().cafile
    new_ca = tmp_path / "new-ca.pem"
    new_ca.write_bytes(Path(old_ca).read_bytes())
    rules = tmp_path / "rules.yaml"
    rules.write_text("deny: []\n", encoding="utf-8")
    engine = PolicyEngine(rules_path=rules)
    monkeypatch.setattr(guard_module, "get_policy_engine", lambda: engine)
    original = engine.check_allowed
    first = [True]

    def mutate(*args, **kwargs):
        result = original(*args, **kwargs)
        if first[0]:
            first[0] = False
            p.write_text(
                p.read_text(encoding="utf-8")
                .replace("console.example", "changed.example")
                .replace("environment: lab", "environment: next")
                .replace(old_ca, str(new_ca)),
                encoding="utf-8",
            )
        return result

    monkeypatch.setattr(engine, "check_allowed", mutate)
    seen, ca = [], []
    original_client = httpx.Client

    def client(**kwargs):
        ca.append(kwargs["verify"])
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        kwargs["transport"] = httpx.MockTransport(
            lambda req: (
                seen.append(req.url.host),
                httpx.Response(200, headers={"content-type": "application/json"}, json=example()),
            )[1]
        )
        return original_client(**kwargs)

    monkeypatch.setattr(adapter.httpx, "Client", client)
    get_hyperarmor_deployment_summary("lab")
    get_hyperarmor_deployment_summary("lab")
    assert seen == ["console.example", "changed.example"]
    assert ca == [old_ca, str(new_ca)]


def test_invalid_alias_config_never_opens_http(tmp_path, monkeypatch):
    import vmware_monitor.ops.hyperarmor as adapter

    p = configure(tmp_path, monkeypatch)
    initial = p.read_text(encoding="utf-8")
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    for target, text in [
        ("missing", initial),
        (
            "lab",
            initial.replace("targets: []", "targets:\n  - name: lab\n    host: vcenter.example"),
        ),
        ("lab", initial.replace("environment: lab", "environment: ''")),
        ("lab", initial.replace("https://console.example", "http://console.example")),
        ("lab", initial + "hyperarmor_consoles: {}\n"),
    ]:
        p.write_text(text, encoding="utf-8")
        with pytest.raises((ValueError, TypeError)):
            adapter.fetch_summary(target, p)


def test_fixed_error_codes_and_summary_freshness(tmp_path, monkeypatch):
    from vmware_monitor.ops.hyperarmor import SummaryError

    p = configure(tmp_path, monkeypatch)

    def response(code, body=None):
        return httpx.MockTransport(
            lambda req: httpx.Response(
                code, headers={"content-type": "application/json"}, content=body or b"{}"
            )
        )

    for status, expected in [
        (401, "AUTHORIZATION_DENIED"),
        (403, "AUTHORIZATION_DENIED"),
        (500, "SERVICE_ERROR"),
        (200, "INVALID_RESPONSE"),
    ]:
        with pytest.raises(SummaryError, match=expected):
            fetch_summary("lab", p, transport=response(status))
    result = fetch_summary(
        "lab",
        p,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200, headers={"content-type": "application/json"}, json=example()
            )
        ),
    )
    assert result["summaryFreshness"] == "unknown" and result["observedAt"]


def test_timeout_and_response_limit(tmp_path, monkeypatch):
    from vmware_monitor.ops.hyperarmor import SummaryError

    p = configure(tmp_path, monkeypatch)

    def timeout(req):
        raise httpx.ReadTimeout("synthetic secret", request=req)

    with pytest.raises(SummaryError, match="TIMEOUT") as exc:
        fetch_summary("lab", p, transport=httpx.MockTransport(timeout))
    assert "synthetic secret" not in str(exc.value)
    with pytest.raises(SummaryError, match="RESPONSE_TOO_LARGE"):
        fetch_summary(
            "lab",
            p,
            transport=httpx.MockTransport(
                lambda req: httpx.Response(
                    200,
                    headers={"content-type": "application/json"},
                    content=b"x" * (1024 * 1024 + 1),
                )
            ),
        )


def test_invalid_config_actual_cli_mcp_no_http(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    p = configure(tmp_path, monkeypatch)
    p.write_text("hyperarmor_consoles: [synthetic-secret\n", encoding="utf-8")
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    r = CliRunner().invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
    assert r.exit_code != 0 and "synthetic-secret" not in r.output
    from mcp.server.fastmcp.exceptions import ToolError
    with pytest.raises(ToolError, match="^INVALID_CONFIGURATION$"):
        get_hyperarmor_deployment_summary("lab")


@pytest.mark.parametrize("case", ["missing", "collision", "empty_env", "duplicate", "bad_ipv6"])
def test_invalid_config_boundaries_no_http(tmp_path, monkeypatch, case):
    from typer.testing import CliRunner

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    content = p.read_text(encoding="utf-8")
    target = "missing" if case == "missing" else "lab"
    if case == "collision":
        content = content.replace("targets: []", "targets:\n  - name: lab\n    host: vc.example")
    if case == "empty_env":
        content = content.replace("environment: lab", "environment: ''")
    if case == "duplicate":
        content += "hyperarmor_consoles: {}\n"
    if case == "bad_ipv6":
        content = content.replace("https://console.example", '"https://[broken"')
    p.write_text(content, encoding="utf-8")
    monkeypatch.setattr(adapter.httpx, "Client", lambda **kw: pytest.fail("HTTP must not start"))
    result = CliRunner().invoke(app, ["hyperarmor-summary", "--target", target, "--config", str(p)])
    assert result.exit_code != 0 and "Traceback" not in result.output
    from mcp.server.fastmcp.exceptions import ToolError
    with pytest.raises(ToolError, match="^INVALID_CONFIGURATION$"):
        get_hyperarmor_deployment_summary(target)


def test_updated_environment_deny_on_next_call(tmp_path, monkeypatch):
    import importlib

    from typer.testing import CliRunner
    from vmware_policy.policy import PolicyEngine

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    guard_module = importlib.import_module("vmware_policy.guard")
    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    rules = tmp_path / "rules.yaml"
    rules.write_text(
        "deny:\n"
        "  - name: deny-next\n"
        '    operations: ["get_hyperarmor_deployment_summary"]\n'
        '    environments: ["next"]\n'
        "    reason: denied\n",
        encoding="utf-8",
    )
    engine = PolicyEngine(rules_path=rules)
    monkeypatch.setattr(guard_module, "get_policy_engine", lambda: engine)
    original = engine.check_allowed
    first = [True]

    def mutate(*args, **kwargs):
        result = original(*args, **kwargs)
        if first[0]:
            first[0] = False
            p.write_text(p.read_text(encoding="utf-8").replace("environment: lab", "environment: next"), encoding="utf-8")
        return result

    monkeypatch.setattr(engine, "check_allowed", mutate)
    requests = []
    original_client = httpx.Client

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(
            lambda req: (
                requests.append(req),
                httpx.Response(200, headers={"content-type": "application/json"}, json=example()),
            )[1]
        )
        return original_client(**kwargs)

    monkeypatch.setattr(adapter.httpx, "Client", client)
    assert (
        CliRunner()
        .invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
        .exit_code
        == 0
    )
    assert len(requests) == 1
    assert "error" in get_hyperarmor_deployment_summary("lab")
    assert len(requests) == 1


def test_entrypoints_preserve_permission_code(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    import vmware_monitor.ops.hyperarmor as adapter
    from vmware_monitor.cli import app
    from vmware_monitor.mcp_server.tools_hyperarmor import get_hyperarmor_deployment_summary

    p = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("VMWARE_MONITOR_CONFIG", str(p))
    client = httpx.Client

    def fake_client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(
            lambda req: httpx.Response(403, text="synthetic-secret")
        )
        return client(**kwargs)

    monkeypatch.setattr(adapter.httpx, "Client", fake_client)
    cli = CliRunner().invoke(app, ["hyperarmor-summary", "--target", "lab", "--config", str(p)])
    assert (
        cli.exit_code != 0
        and "AUTHORIZATION_DENIED" in cli.output
        and "synthetic-secret" not in cli.output
    )
    result = get_hyperarmor_deployment_summary("lab")
    assert result.get("error") == "AUTHORIZATION_DENIED" and "synthetic-secret" not in str(result)


def test_summary_age_and_future_clock_are_explicit(tmp_path, monkeypatch):
    p = configure(tmp_path, monkeypatch)
    body = example()
    result = fetch_summary(
        "lab",
        p,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, headers={"content-type": "application/json"}, json=body)
        ),
    )
    assert type(result["summaryAgeSeconds"]) is int and result["summaryAgeSeconds"] >= 0
    assert result["summaryFreshness"] == "unknown"
    body["asOf"] = "2999-01-01T00:00:00Z"
    future = fetch_summary(
        "lab",
        p,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, headers={"content-type": "application/json"}, json=body)
        ),
    )
    assert future["summaryAgeSeconds"] is None and future["summaryFreshness"] == "unknown"
