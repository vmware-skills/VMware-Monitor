"""Current-session object reads, distinct from root/role/IdP administration facts."""

from __future__ import annotations

import hashlib
import re
import ssl
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from pyVmomi import vim, vmodl
from vmware_policy import sanitize
from vmware_policy._redaction import _redact_secrets_text

_TYPES = {
    name: getattr(vim, name)
    for name in (
        "VirtualMachine",
        "Folder",
        "Datacenter",
        "ComputeResource",
        "ClusterComputeResource",
        "HostSystem",
        "Datastore",
        "ResourcePool",
        "Network",
    )
}
_ID = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,127}")
# Plugin-defined privilege segments can contain internal hyphens.
_PRIV = re.compile(
    r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*(?:\.[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)+"
)


class SecurityAccessError(ValueError):
    """Invalid public request; no values from the request in the diagnostic."""


def validate_request(
    *,
    entity_type: str,
    entity_id: str,
    privileges: list[str],
    expected_vcenter_uuid: str | None = None,
    expected_subject: str | None = None,
) -> None:
    if (
        type(entity_type) is not str
        or entity_type not in _TYPES
        or type(entity_id) is not str
        or not _ID.fullmatch(entity_id)
        or type(privileges) is not list
        or not privileges
        or any(type(p) is not str or len(p) > 128 or not _PRIV.fullmatch(p) for p in privileges)
        or len(privileges) != len(set(privileges))
    ):
        raise SecurityAccessError(
            "Select a supported entity type, stable MoID and distinct privilege IDs."
        )
    if expected_vcenter_uuid is not None:
        try:
            UUID(expected_vcenter_uuid)
        except (ValueError, TypeError, AttributeError) as exc:
            raise SecurityAccessError("Expected vCenter identity must be a UUID.") from exc
    if expected_subject is not None and (
        type(expected_subject) is not str
        or not expected_subject
        or len(expected_subject) > 256
        or any(ord(c) < 32 for c in expected_subject)
    ):
        raise SecurityAccessError("Expected subject must be the current vCenter session user.")


def _safe(value: Any) -> str:
    return sanitize(_redact_secrets_text(str(value)), 200)


def _ref(entity: Any) -> dict:
    moid, kind = getattr(entity, "_moId", None), getattr(entity, "_wsdlName", None)
    if type(moid) is not str or not _ID.fullmatch(moid) or kind not in _TYPES:
        raise SecurityAccessError("The platform returned an unsupported object reference.")
    return {"type": kind, "id": moid}


def _reason(exc: Exception) -> str:
    if isinstance(exc, vim.fault.NoPermission):
        return "no_permission"
    if isinstance(exc, vim.fault.NotAuthenticated):
        return "not_authenticated"
    if isinstance(exc, vmodl.fault.ManagedObjectNotFound):
        return "entity_unavailable"
    if isinstance(exc, (vmodl.fault.NotSupported, vmodl.fault.MethodNotFound)):
        return "unsupported_method"
    return "api_read_failed"


def connection_error_report(exc: Exception, target: str | None) -> dict:
    """Closed connection-stage diagnostics; never return external exception text."""
    cause = exc.__cause__ if exc.__cause__ is not None else exc
    reason = _reason(cause)
    if isinstance(cause, vim.fault.InvalidLogin):
        reason = "authentication_refused"
    elif isinstance(cause, ssl.SSLError):
        reason = "tls_validation_failed"
    elif isinstance(cause, TimeoutError):
        reason = "connection_timeout"
    elif type(exc).__name__ == "UnknownTargetError":
        reason = "unknown_target_alias"
    elif type(exc).__name__ == "NoVSphereRoleError":
        reason = "no_vsphere_role"
    elif reason == "api_read_failed":
        reason = "configuration_or_connection_unavailable"
    return {
        "schema_version": 1,
        "kind": "permission_exposure_error",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "target": {"name": _safe(target) if target is not None else None, "type": "unknown"},
        "stage": "connection",
        "reason_code": reason,
        "error": "Selected vCenter connection unavailable. Check the configured alias, "
        "authentication and TLS prerequisites; retain this reason code.",
    }


def _unknown(report: dict, reason: str) -> dict:
    report["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
    report["reason_code"] = reason
    report["error"] = (
        "Permission evidence is incomplete; check the reported session, object and query scope."
    )
    report["effective_access"]["status"] = "unknown"
    report["effective_access"]["privileges"] = {
        p: "unknown" for p in report["effective_access"]["privileges"]
    }
    return report


def _enumeration_gap(report: dict, reason: str, *, discard: bool = True) -> None:
    if discard:
        report["permission_enumeration"] = {
            "status": "unknown",
            "coverage": "caller_visible_only",
            "source": "AuthorizationManager.RetrieveEntityPermissions/roleList",
            "rows": [],
            "role_definitions": [],
        }
    report["permission_enumeration"]["status"] = "unknown"
    report["permission_enumeration"]["reason_code"] = reason
    report["reason_code"] = "permission_enumeration_incomplete"
    report["error"] = (
        "Administrative enumeration is incomplete; separately validated object facts are retained."
    )


def _answers(rows: Any, selected: dict, privileges: list[str]) -> dict | None:
    if not isinstance(rows, (list, tuple)) or len(rows) != 1:
        return None
    try:
        if _ref(rows[0].entity) != selected:
            return None
        values = rows[0].privAvailability
        if not isinstance(values, (list, tuple)) or len(values) != len(privileges):
            return None
        result = {}
        for value in values:
            if (
                value.privId not in privileges
                or value.privId in result
                or type(value.isGranted) is not bool
            ):
                return None
            result[value.privId] = (
                "granted_on_entity" if value.isGranted else "not_granted_on_entity"
            )
        return result if set(result) == set(privileges) else None
    except (AttributeError, TypeError, SecurityAccessError):
        return None


def _enumeration(am: Any, entity: Any) -> dict:
    permissions = am.RetrieveEntityPermissions(entity=entity, inherited=True)
    definitions = am.roleList
    result = {
        "status": "observed",
        "source": "AuthorizationManager.RetrieveEntityPermissions/roleList",
        "inherited_requested": True,
        "coverage": "caller_visible_only",
        "directory_membership": "unknown",
        "rows": [],
        "role_definitions": [],
    }
    if permissions is None or definitions is None:
        result["status"] = "unknown"
        result["reason_code"] = "missing_enumeration_response"
        return result
    if not isinstance(permissions, (list, tuple)) or not isinstance(definitions, (list, tuple)):
        raise SecurityAccessError("Permission enumeration response is incomplete.")
    role_ids = set()
    for row in permissions:
        if (
            type(row.roleId) is not int
            or type(row.group) is not bool
            or type(row.propagate) is not bool
            or type(row.principal) is not str
        ):
            raise SecurityAccessError("Permission enumeration response is incomplete.")
        role_ids.add(row.roleId)
        result["rows"].append(
            {
                "defined_on": _ref(row.entity),
                "principal": _safe(row.principal),
                "group": row.group,
                "role_id": row.roleId,
                "propagate": row.propagate,
            }
        )
    found = set()
    for role in definitions:
        if role.roleId not in role_ids:
            continue
        if role.roleId in found:
            raise SecurityAccessError("Duplicate role definition.")
        found.add(role.roleId)
        privileges = getattr(role, "privilege", None)
        valid = isinstance(privileges, (list, tuple)) and all(
            type(p) is str and _PRIV.fullmatch(p) for p in privileges
        )
        result["role_definitions"].append(
            {
                "role_id": role.roleId,
                "name": _safe(role.name),
                "privileges": list(privileges) if valid else None,
                "status": "observed" if valid else "unknown",
            }
        )
        if not valid:
            result["status"] = "unknown"
    if found != role_ids:
        result["status"] = "unknown"
        result["reason_code"] = "missing_role_definitions"
    return result


def permission_exposure_report(
    si: Any,
    *,
    target: str,
    entity_type: str,
    entity_id: str,
    privileges: list[str],
    expected_vcenter_uuid: str | None = None,
    expected_subject: str | None = None,
    exposure_evidence: dict | None = None,
) -> dict:
    """Read one explicit object/current session; never query another user or change grants."""
    validate_request(
        entity_type=entity_type,
        entity_id=entity_id,
        privileges=privileges,
        expected_vcenter_uuid=expected_vcenter_uuid,
        expected_subject=expected_subject,
    )
    selected_exposure = None
    if exposure_evidence is not None:
        from vmware_monitor.ops.management_exposure import ExposureEvidenceError, exposure_report

        try:
            selected_exposure = exposure_report(exposure_evidence)
        except ExposureEvidenceError as exc:
            raise SecurityAccessError(
                "Invalid endpoint evidence; use the version-1 schema."
            ) from exc
    report = {
        "schema_version": 1,
        "kind": "permission_exposure_report",
        "report_id": str(uuid4()),
        "target": {"name": _safe(target), "type": "unknown"},
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "binding": {
            "target": _safe(target),
            "vcenter_instance_uuid": None,
            "entity": {"type": entity_type, "id": entity_id},
            "subject": None,
            "subject_identity": None,
        },
        "session": {
            "status": "unknown",
            "scope": "current_session",
            "source": "SessionManager.currentSession/SessionIsActive",
        },
        "root_scope": "separate_existing_access_info",
        "effective_access": {
            "status": "unknown",
            "source": "AuthorizationManager.HasPrivilegeOnEntities",
            "scope": "selected_entity_current_session",
            "privileges": {p: "unknown" for p in privileges},
        },
        "permission_enumeration": {
            "status": "unknown",
            "coverage": "caller_visible_only",
            "rows": [],
            "role_definitions": [],
        },
        "identity_provider": {
            "status": "unknown",
            "reason_code": "no_authorized_membership_source",
        },
        "management_exposure": {
            "status": "unknown",
            "global_exposure": "unknown",
            "observations": [],
            "static_rules": [],
        },
        "reason_code": "not_observed",
    }
    if selected_exposure is not None:
        report["management_exposure"] = selected_exposure
    try:
        about = si.content.about
        if about.apiType != "VirtualCenter":
            if about.apiType == "HostAgent":
                report["target"]["type"] = "esxi"
            return _unknown(report, "vcenter_only_capability")
        report["target"]["type"] = "vcenter"
        instance = str(UUID(about.instanceUuid))
        report["binding"]["vcenter_instance_uuid"] = instance
        if expected_vcenter_uuid and instance != str(UUID(expected_vcenter_uuid)):
            return _unknown(report, "vcenter_identity_mismatch")
        manager = si.content.sessionManager
        session = manager.currentSession
        key, user = getattr(session, "key", None), getattr(session, "userName", None)
        if type(key) is not str or not key or type(user) is not str or not user:
            return _unknown(report, "current_session_unavailable")
        report["binding"]["subject"] = _safe(user)
        report["binding"]["subject_identity"] = {
            "scheme": "vcenter-uuid-userName-sha256-v1",
            "value": hashlib.sha256((instance + "\0" + user).encode("utf-8")).hexdigest(),
        }
        if expected_subject is not None and user != expected_subject:
            return _unknown(report, "subject_mismatch")
        if manager.SessionIsActive(sessionID=key, userName=user) is not True:
            return _unknown(report, "session_not_active")
        entity = _TYPES[entity_type](entity_id, si._stub)
        # Explicit property read proves this exact typed reference resolves; its mutable name
        # is deliberately not used for identity or returned in the report.
        entity.name
        am = si.content.authorizationManager
        rows = am.HasPrivilegeOnEntities(entity=[entity], sessionId=key, privId=privileges)
        answers = _answers(rows, report["binding"]["entity"], privileges)
        if answers is None:
            return _unknown(report, "incomplete_or_misbound_privilege_response")
        after = manager.currentSession
        if getattr(after, "key", None) != key or getattr(after, "userName", None) != user:
            return _unknown(report, "current_session_changed")
        if manager.SessionIsActive(sessionID=key, userName=user) is not True:
            return _unknown(report, "session_not_active")
        report["session"]["status"] = "validated"
        report["effective_access"]["status"] = "observed"
        report["effective_access"]["privileges"] = answers
        report["reason_code"] = "selected_object_session_observed"
        report["effective_access"]["observed_at_utc"] = datetime.now(timezone.utc).isoformat()
        report["session"]["scope"] = "effective_access_window"
        try:
            report["permission_enumeration"] = _enumeration(am, entity)
            report["permission_enumeration"]["observed_at_utc"] = datetime.now(
                timezone.utc
            ).isoformat()
            enum_after = manager.currentSession
            if (
                getattr(enum_after, "key", None) != key
                or getattr(enum_after, "userName", None) != user
            ):
                _enumeration_gap(report, "current_session_changed")
            elif manager.SessionIsActive(sessionID=key, userName=user) is not True:
                _enumeration_gap(report, "session_not_active")
            elif report["permission_enumeration"]["status"] != "observed":
                _enumeration_gap(report, "incomplete_enumeration_response", discard=False)
        except SecurityAccessError:
            _enumeration_gap(report, "incomplete_enumeration_or_identity")
        except Exception as exc:
            _enumeration_gap(report, _reason(exc))
        if selected_exposure is not None:
            report["management_exposure"] = selected_exposure
        report["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
        return report
    except SecurityAccessError:
        return _unknown(report, "incomplete_enumeration_or_identity")
    except Exception as exc:
        return _unknown(report, _reason(exc))
