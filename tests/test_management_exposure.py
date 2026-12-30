import copy
import json

import pytest

from vmware_monitor.ops import management_exposure as exposure


def sample():
    return {
        "schema_version": 1,
        "endpoint_alias": "vc-fixture",
        "observations": [
            {
                "source_id": "export-1",
                "vantage_id": "admin-lan",
                "destination_alias": "vc-fixture",
                "service": "vsphere-soap",
                "observed_at_utc": "2026-12-25T00:00:00Z",
                "reachable": True,
                "tls_verified": False,
                "path": "direct",
            }
        ],
        "static_rules": [
            {
                "source_id": "firewall-1",
                "destination_alias": "vc-fixture",
                "service": "vsphere-soap",
                "observed_at_utc": "2026-12-25T00:00:00Z",
                "decision": "deny",
                "coverage": "selected_rule_only",
            }
        ],
    }


def test_vantage_static_rule_and_global_are_separate():
    r = exposure.exposure_report(sample())
    assert r["observations"][0]["reachable"] is True
    assert r["observations"][0]["tls_verified"] is False
    assert r["static_rules"][0]["decision"] == "deny"
    assert r["global_exposure"] == "unknown"
    assert r["scope"] == "provided_unverified_historical"
    assert r["independent_vantage_verification"] == "unknown"


def test_multiple_declared_vantages_do_not_attest_independence():
    value = sample()
    second = copy.deepcopy(value["observations"][0])
    second.update(source_id="export-2", vantage_id="internet-lan")
    value["observations"].append(second)
    r = exposure.exposure_report(value)
    assert r["provided_vantage_count"] == 2
    assert r["independent_vantage_verification"] == "unknown"
    assert r["global_exposure"] == "unknown"


def test_empty_evidence_is_unknown_not_no_exposure():
    r = exposure.exposure_report({"schema_version": 1, "endpoint_alias": "vc-fixture"})
    assert r["status"] == "unknown"
    assert r["observations"] == [] and r["static_rules"] == []
    assert r["global_exposure"] == "unknown"


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": True},
        {"password": "PRIVATE-SENTINEL"},
        {"endpoint_alias": "https://private.invalid"},
        {"observations": [{"secret": "PRIVATE-SENTINEL"}]},
        {"static_rules": {}},
    ],
)
def test_closed_root_and_row_schema(change):
    value = sample()
    value.update(change)
    with pytest.raises(exposure.ExposureEvidenceError) as exc:
        exposure.exposure_report(value)
    assert "PRIVATE-SENTINEL" not in str(exc.value)


@pytest.mark.parametrize(
    "key,value",
    [
        ("destination_alias", "another-target"),
        ("reachable", 1),
        ("tls_verified", "true"),
        ("observed_at_utc", "2026-12-25"),
        ("path", "PRIVATE-SENTINEL"),
    ],
)
def test_bad_destination_time_and_types_do_not_become_facts(key, value):
    data = sample()
    data["observations"][0][key] = value
    with pytest.raises(exposure.ExposureEvidenceError):
        exposure.exposure_report(data)


def test_parser_performs_no_socket_or_file_write(monkeypatch):
    import socket

    def no_network(*args, **kwargs):
        raise AssertionError("unexpected endpoint probe")

    monkeypatch.setattr(socket, "create_connection", no_network)
    result = exposure.exposure_report(sample())
    assert result["observations"][0]["source_id"] == "export-1"
    assert "PRIVATE-SENTINEL" not in json.dumps(result)


def test_non_string_service_is_a_closed_schema_error():
    data = sample()
    data["observations"][0]["service"] = []
    with pytest.raises(exposure.ExposureEvidenceError):
        exposure.exposure_report(data)
