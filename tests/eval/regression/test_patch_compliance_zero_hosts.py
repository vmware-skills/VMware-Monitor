"""Regression — a cluster with no hosts is "nothing evaluated", not "compliant".

Found 2026-12-12 on the lab home-vcenter 8.0.3 (build 24022515), cluster
``cls01``. Two failures surfaced from the same ``patch compliance`` call:

* the CLI read ``result["note"]`` unconditionally. ``get_patch_compliance``
  stopped returning ``note`` in v1.10.0 (commit 4dc57f7) while its docstring
  still advertised it, so the live command died with ``KeyError: 'note'`` —
  which ``cli_errors`` then translated into the misleading
  "Missing config key or password env var".
* vCenter answered ``status: COMPLIANT`` for a cluster with zero hosts and the
  tool passed it through. Nothing was evaluated, yet the read looked like a
  clean bill of health (空结果读作通过 / empty result read as a pass).

The three contracts pinned here:

* a result without ``note`` must be printable — the CLI does not require it;
* ``hosts_total == 0`` must be ``unknown`` with a reason, never ``COMPLIANT``;
* a cluster with hosts that are all compliant must still be ``COMPLIANT`` — the
  fix must not turn every result into "unknown".
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from vmware_monitor.cli import app
from vmware_monitor.ops import patching

runner = CliRunner()

_TARGET = SimpleNamespace(
    name="home-vcenter",
    host="vc.example.test",
    port=443,
    verify_ssl=False,
    username="reader",
    password="not-used",
)


class _FakeRest:
    def __init__(self, payload):
        self._payload = payload

    def get_json(self, path):
        return self._payload


def _compliance(monkeypatch, payload):
    monkeypatch.setattr(patching, "VsphereRest", lambda target: _FakeRest(payload))
    return patching.get_patch_compliance(_TARGET, "domain-c1")


def _fake_target_config(monkeypatch):
    monkeypatch.setattr(
        "vmware_monitor.cli_vsphere91._target_config",
        lambda target, config: (_TARGET, _TARGET.name),
    )


@pytest.mark.unit
def test_cli_compliance_does_not_require_a_note(monkeypatch):
    """Pre-fix this was KeyError('note') → exit 1 + "Missing config key"."""
    _fake_target_config(monkeypatch)
    monkeypatch.setattr(
        patching,
        "get_patch_compliance",
        lambda target, cluster: {
            "available": True,
            "cluster": cluster,
            "status": "COMPLIANT",
            "hosts_total": 2,
            "non_compliant_hosts": 0,
        },
    )
    result = runner.invoke(app, ["patch", "compliance", "domain-c1", "--target", "home-vcenter"])
    assert result.exit_code == 0, result.output
    assert "Traceback" not in result.output
    assert "Missing config key" not in result.output
    assert "COMPLIANT" in result.output


@pytest.mark.unit
def test_zero_hosts_is_unknown_with_a_reason(monkeypatch):
    """vCenter says COMPLIANT for an empty cluster; nothing was evaluated."""
    out = _compliance(monkeypatch, {"status": "COMPLIANT", "hosts": {}})
    assert out["hosts_total"] == 0
    assert out["status"] != "COMPLIANT"
    assert out["status"] == "unknown"
    assert "no hosts" in out["reason"]
    assert "nothing evaluated" in out["reason"]


@pytest.mark.unit
def test_cli_zero_hosts_prints_the_reason(monkeypatch):
    _fake_target_config(monkeypatch)
    monkeypatch.setattr(
        patching,
        "get_patch_compliance",
        lambda target, cluster: {
            "available": True,
            "cluster": cluster,
            "status": "unknown",
            "hosts_total": 0,
            "non_compliant_hosts": None,
            "reason": "cluster has no hosts — nothing evaluated, not compliant",
        },
    )
    result = runner.invoke(app, ["patch", "compliance", "domain-c1", "--target", "home-vcenter"])
    assert result.exit_code == 0, result.output
    assert "unknown" in result.output
    assert "nothing evaluated" in result.output


@pytest.mark.unit
def test_all_compliant_hosts_are_still_compliant(monkeypatch):
    """The zero-host guard must not degrade the normal all-clear case."""
    out = _compliance(
        monkeypatch,
        {
            "status": "COMPLIANT",
            "hosts": {
                "host-1": {"status": "COMPLIANT"},
                "host-2": {"compliance_status": "COMPLIANT"},
            },
        },
    )
    assert out["hosts_total"] == 2
    assert out["status"] == "COMPLIANT"
    assert out.get("reason") is None
    assert out["non_compliant_hosts"] == 0
