"""Pure projection of documented HyperArmor deployment counts."""

from datetime import datetime


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("invalid deployment summary")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("invalid deployment summary") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("invalid deployment summary")
    return value


def project(payload):
    if not isinstance(payload, dict):
        raise ValueError("invalid deployment summary")

    def count(obj, key):
        value = obj.get(key) if isinstance(obj, dict) else None
        if type(value) is not int or value < 0:
            raise ValueError("invalid deployment summary")
        return value

    totals = payload.get("totals")
    if not isinstance(totals, dict):
        raise ValueError("invalid deployment summary")
    total = count(totals, "hypervisors")
    rollout = totals.get("agentRollout")
    enrollment = totals.get("enrollment")
    inventory = totals.get("inventory")
    r = {k: count(rollout, k) for k in ("installed", "notInstalled", "unknown", "queryFailed")}
    e = {k: count(enrollment, k) for k in ("enrolled", "pending", "failed", "notEnrolled")}
    if sum(r.values()) != total or sum(e.values()) != total:
        raise ValueError("invalid deployment summary")
    as_of = payload.get("asOf")
    observed = inventory.get("lastObservedAt") if isinstance(inventory, dict) else None
    if (
        not isinstance(as_of, str)
        or not as_of
        or (observed is not None and not isinstance(observed, str))
    ):
        raise ValueError("invalid deployment summary")
    _timestamp(as_of)
    if observed is not None:
        _timestamp(observed)
    return {
        "asOf": as_of,
        "inventoryFreshnessMinutes": count(payload, "inventoryFreshnessMinutes"),
        "totals": {
            "hypervisors": total,
            "agentRollout": r,
            "enrollment": e,
            "inventory": {"stale": count(inventory, "stale"), "lastObservedAt": observed},
        },
        "outOfScopeHypervisors": count(payload, "outOfScopeHypervisors"),
        "staleInventoryExcluded": count(payload, "staleInventoryExcluded"),
    }
