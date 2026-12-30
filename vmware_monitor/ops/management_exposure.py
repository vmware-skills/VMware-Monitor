"""Local provided endpoint facts; no discovery, probe or firewall mutation."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
_SERVICES = {"vsphere-soap", "mcp-http", "mcp-https", "management-https"}


class ExposureEvidenceError(ValueError):
    """Closed diagnostic; input values are never interpolated."""


def _invalid():
    raise ExposureEvidenceError(
        "Invalid endpoint evidence; use the version-1 source, time and field schema."
    )


def _object(value: Any, allowed: set[str], required: set[str]) -> dict:
    if type(value) is not dict or not required <= set(value) <= allowed:
        _invalid()
    return value


def _id(value: Any) -> str:
    if type(value) is not str or not _ID.fullmatch(value):
        _invalid()
    return value


def _utc(value: Any) -> str:
    if type(value) is not str:
        _invalid()
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None or result.utcoffset() is None:
            _invalid()
        return result.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        _invalid()


def exposure_report(evidence: dict) -> dict:
    """Keep reachability, TLS, selected static rules and source independence separate."""
    value = _object(
        evidence,
        {"schema_version", "endpoint_alias", "observations", "static_rules"},
        {"schema_version", "endpoint_alias"},
    )
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        _invalid()
    endpoint = _id(value["endpoint_alias"])
    observed = value.get("observations", [])
    rules = value.get("static_rules", [])
    if type(observed) is not list or type(rules) is not list:
        _invalid()
    common = {"source_id", "destination_alias", "service", "observed_at_utc"}
    result = {
        "schema_version": 1,
        "endpoint_alias": endpoint,
        "status": "unknown",
        "scope": "provided_unverified_historical",
        "global_exposure": "unknown",
        "independent_vantage_verification": "unknown",
        "observations": [],
        "static_rules": [],
        "provided_vantage_count": 0,
    }
    for rows, lane, extra in (
        (observed, "observations", {"vantage_id", "reachable", "tls_verified", "path"}),
        (rules, "static_rules", {"decision", "coverage"}),
    ):
        for item in rows:
            required = common | (
                {"vantage_id", "reachable", "tls_verified", "path"}
                if lane == "observations"
                else {"decision", "coverage"}
            )
            row = _object(item, common | extra, required)
            if (
                _id(row["destination_alias"]) != endpoint
                or type(row["service"]) is not str
                or row["service"] not in _SERVICES
            ):
                _invalid()
            selected = {
                "source_id": _id(row["source_id"]),
                "destination_alias": endpoint,
                "service": row["service"],
                "observed_at_utc": _utc(row["observed_at_utc"]),
            }
            if lane == "observations":
                if (
                    row["reachable"] is not None
                    and type(row["reachable"]) is not bool
                    or row["tls_verified"] is not None
                    and type(row["tls_verified"]) is not bool
                    or row["path"] not in ("direct", "proxy", "unknown")
                ):
                    _invalid()
                selected.update(
                    vantage_id=_id(row["vantage_id"]),
                    reachable=row["reachable"],
                    tls_verified=row["tls_verified"],
                    path=row["path"],
                )
            else:
                if row["decision"] not in ("allow", "deny", "unknown") or row["coverage"] not in (
                    "selected_rule_only",
                    "provided_rule_set_unknown_completeness",
                ):
                    _invalid()
                selected.update(decision=row["decision"], coverage=row["coverage"])
            result[lane].append(selected)
    result["provided_vantage_count"] = len({r["vantage_id"] for r in result["observations"]})
    if result["observations"] or result["static_rules"]:
        result["status"] = "provided_observations"
    return result
