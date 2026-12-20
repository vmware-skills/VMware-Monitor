"""Event projections retain vendor identity and typed matching facts."""

from datetime import datetime, timezone
from types import SimpleNamespace

from pyVmomi import vim

from vmware_monitor.ops import health


def test_real_sdk_events_keep_ids_objects_and_permission_fields(monkeypatch):
    instant = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
    events = [
        vim.event.EventEx(
            key=11,
            createdTime=instant,
            eventTypeId="esx.audit.ssh.enabled",
            objectId="host-1",
            objectType=vim.HostSystem,
            objectName="host",
            severity="info",
            fullFormattedMessage="ssh enabled",
            userName="operator",
        ),
        vim.event.PermissionAddedEvent(
            key=12,
            createdTime=instant,
            entity=vim.event.ManagedEntityEventArgument(
                name="Inventory", entity=vim.Folder("group-d1")
            ),
            role=vim.event.RoleEventArgument(roleId=-1, name="Admin"),
            principal="lab-user",
            group=False,
            propagate=False,
            fullFormattedMessage="permission added",
            userName="operator",
        ),
        vim.event.BadUsernameSessionEvent(
            key=13,
            createdTime=instant,
            ipAddress="192.0.2.10",
            fullFormattedMessage="failed logon",
            userName="lab-user",
        ),
    ]
    manager = SimpleNamespace(description=SimpleNamespace(eventInfo=[]))
    si = SimpleNamespace(RetrieveContent=lambda: SimpleNamespace(eventManager=manager))
    monkeypatch.setattr(
        health, "read_events", lambda *a, **k: health.EventRead(tuple(events), False)
    )
    out = health.get_recent_events(
        si,
        severity="info",
        include_routine=True,
        start="2026-12-20T11:00:00Z",
        end="2026-12-20T13:00:00Z",
    )
    rows = {r["event_id"]: r for r in out["items"]}
    assert rows["11"]["entity_ref"]["id"] == "host-1"
    assert rows["11"]["event_time_utc"] == "2026-12-20T12:00:00+00:00"
    assert rows["12"]["entity_ref"]["id"] == "group-d1"
    assert rows["12"]["event_details"]["role_id"] == -1
    assert rows["12"]["event_details"]["group"] is False
    assert rows["12"]["event_details"]["propagate"] is False
    assert rows["13"]["event_details"]["peer_ip"] == "192.0.2.10"


def test_missing_native_identity_and_naive_clock_stay_unknown():
    from vmware_monitor.ops._event_evidence import event_evidence

    event = SimpleNamespace(createdTime=datetime(2026, 12, 20, 12), key=True)
    out = event_evidence(event)
    assert out["event_id"] is None
    assert out["event_time_utc"] is None
    assert out["event_time_basis"] == "unknown"
    assert out["entity_ref"]["id"] is None


def test_permission_update_retains_previous_role_and_false_flags():
    from vmware_monitor.ops._event_evidence import event_evidence

    event = vim.event.PermissionUpdatedEvent(
        key=14,
        createdTime=datetime(2026, 12, 20, 12, tzinfo=timezone.utc),
        role=vim.event.RoleEventArgument(roleId=-1, name="Admin"),
        prevRole=vim.event.RoleEventArgument(roleId=0, name="NoAccess"),
        propagate=True,
        prevPropagate=False,
        group=False,
        principal="lab-user",
    )
    out = event_evidence(event)
    assert out["event_details"]["previous_role_id"] == 0
    assert out["event_details"]["previous_propagate"] is False
