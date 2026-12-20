"""Local projections of reported event identity and typed observation fields."""

from datetime import datetime, timezone

from vmware_policy import sanitize


def _text(value):
    return sanitize(value, 300) if isinstance(value, str) and value else None


def _integer(value):
    return value if type(value) is int else None


def _entity(event):
    arg = getattr(event, "entity", None)
    ref = getattr(arg, "entity", None)
    if ref is not None:
        return {
            "id": _text(getattr(ref, "_moId", None)),
            "type": _text(type(ref).__name__),
            "name": _text(getattr(arg, "name", None)),
        }
    object_id = _text(getattr(event, "objectId", None))
    if object_id:
        kind = getattr(event, "objectType", None)
        return {
            "id": object_id,
            "type": _text(kind.__name__ if isinstance(kind, type) else kind),
            "name": _text(getattr(event, "objectName", None)),
        }
    for field, reference in [
        ("vm", "vm"),
        ("host", "host"),
        ("computeResource", "computeResource"),
        ("datacenter", "datacenter"),
        ("ds", "datastore"),
        ("net", "network"),
    ]:
        arg = getattr(event, field, None)
        ref = getattr(arg, reference, None)
        if ref is not None:
            return {
                "id": _text(getattr(ref, "_moId", None)),
                "type": _text(type(ref).__name__),
                "name": _text(getattr(arg, "name", None)),
            }
    return {"id": None, "type": None, "name": None}


def event_evidence(event):
    """Read data-object fields only; managed references supply local IDs, no RPCs."""
    role = getattr(event, "role", None)
    previous = getattr(event, "prevRole", None)
    details = {
        "principal": _text(getattr(event, "principal", None)),
        "role_id": _integer(getattr(role, "roleId", None)),
        "role_name": _text(getattr(role, "name", None)),
        "previous_role_id": _integer(getattr(previous, "roleId", None)),
        "peer_ip": _text(getattr(event, "ipAddress", None)),
    }
    for output, field in [
        ("group", "group"),
        ("propagate", "propagate"),
        ("previous_propagate", "prevPropagate"),
    ]:
        value = getattr(event, field, None)
        if type(value) is bool:
            details[output] = value
    created = getattr(event, "createdTime", None)
    known_time = isinstance(created, datetime) and created.utcoffset() is not None
    key = _integer(getattr(event, "key", None))
    return {
        "event_id": str(key) if key is not None else None,
        "event_time_utc": created.astimezone(timezone.utc).isoformat() if known_time else None,
        "event_time_basis": "event_created_time" if known_time else "unknown",
        "entity_ref": _entity(event),
        "event_details": {k: v for k, v in details.items() if v is not None},
    }
