import pytest

from vmware_monitor.ops.hyperarmor_projection import project


def example():
    return {
        "asOf": "2026-01-01T00:00:00Z",
        "inventoryFreshnessMinutes": 30,
        "totals": {
            "hypervisors": 4,
            "agentRollout": {"installed": 1, "notInstalled": 1, "unknown": 1, "queryFailed": 1},
            "enrollment": {"enrolled": 1, "pending": 1, "failed": 1, "notEnrolled": 1},
            "inventory": {"stale": 2, "lastObservedAt": None},
        },
        "outOfScopeHypervisors": 3,
        "staleInventoryExcluded": 1,
        "rows": [{"displayName": "private-canary"}],
    }


def test_counts_and_exclusions_do_not_disclose_rows():
    value = project(example())
    assert value["totals"]["agentRollout"]["queryFailed"] == 1
    assert value["totals"]["inventory"]["stale"] == 2
    assert value["staleInventoryExcluded"] == 1
    assert "private-canary" not in str(value)


def test_inconsistent_counts_fail_closed():
    payload = example()
    payload["totals"]["agentRollout"]["unknown"] = 0
    with pytest.raises(ValueError):
        project(payload)
