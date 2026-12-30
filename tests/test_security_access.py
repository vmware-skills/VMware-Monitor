"""Object privileges require a valid bound session, never an all-false shortcut."""

from types import SimpleNamespace

import pytest
from pyVmomi import vim

from vmware_monitor.ops import security_access as access

UUID = "11111111-1111-4111-8111-111111111111"
PRIV = "System.View"
SECRET = "SESSION-PRIVATE-SENTINEL"


class Stub:
    def InvokeAccessor(self, entity, prop):  # noqa: N802 - pyVmomi stub protocol
        assert prop.name == "name"
        return "PRIVATE-OBJECT-NAME-SENTINEL"


class Platform:
    def __init__(self):
        self._stub = Stub()
        self.calls = []
        self.active = [True, True, True]
        self.answer = None
        self.permission_parent = vim.Folder("group-v1", self._stub)
        self.session = SimpleNamespace(key=SECRET, userName="operator")
        self.manager = SimpleNamespace(SessionIsActive=self.session_active)
        self.manager.currentSession = self.session
        self.auth = SimpleNamespace(
            HasPrivilegeOnEntities=self.privileges,
            RetrieveEntityPermissions=self.enumerate,
            roleList=[SimpleNamespace(roleId=7, name="ReadOnly", privilege=[PRIV])],
        )
        self.content = SimpleNamespace(
            about=SimpleNamespace(apiType="VirtualCenter", instanceUuid=UUID, apiVersion="9.0"),
            sessionManager=self.manager,
            authorizationManager=self.auth,
        )

    def session_active(self, sessionID, userName):  # noqa: N803 - SOAP parameter names
        self.calls.append(("session", sessionID, userName))
        assert sessionID == SECRET and userName == "operator"
        return self.active.pop(0)

    def privileges(self, entity, sessionId, privId):  # noqa: N803 - SOAP parameter names
        self.calls.append(("privileges", entity[0]._moId, sessionId, privId))
        if self.answer is not None:
            return self.answer(entity)
        return [
            SimpleNamespace(
                entity=entity[0],
                privAvailability=[SimpleNamespace(privId=p, isGranted=False) for p in privId],
            )
        ]

    def enumerate(self, entity, inherited):
        self.calls.append(("enumerate", entity._moId, inherited))
        return [
            SimpleNamespace(
                entity=self.permission_parent,
                principal="operator",
                group=False,
                roleId=7,
                propagate=True,
            )
        ]


def report(si, **kwargs):
    return access.permission_exposure_report(
        si,
        target="vc-fixture",
        entity_type="VirtualMachine",
        entity_id="vm-42",
        privileges=[PRIV],
        **kwargs,
    )


def test_valid_session_false_is_an_entity_negative():
    si = Platform()
    r = report(si)
    assert r["session"]["status"] == "validated"
    assert r["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert r["binding"]["vcenter_instance_uuid"] == UUID
    assert r["binding"]["entity"] == {"type": "VirtualMachine", "id": "vm-42"}
    assert r["root_scope"] == "separate_existing_access_info"
    assert not any("root" in str(c) for c in si.calls)


def test_expired_session_all_false_never_becomes_missing_grant():
    si = Platform()
    si.active = [False]
    r = report(si)
    assert r["effective_access"]["privileges"][PRIV] == "unknown"
    assert r["reason_code"] == "session_not_active"
    assert not any(c[0] == "privileges" for c in si.calls)


def test_expiry_during_query_invalidates_answers():
    si = Platform()
    si.active = [True, False]
    r = report(si)
    assert r["effective_access"]["privileges"][PRIV] == "unknown"
    assert r["reason_code"] == "session_not_active"


def test_subject_mismatch_stops_before_privilege_query():
    si = Platform()
    r = report(si, expected_subject="another-user")
    assert r["reason_code"] == "subject_mismatch"
    assert not si.calls


@pytest.mark.parametrize("shape", ["missing", "duplicate", "wrong_entity", "non_bool"])
def test_incomplete_or_misbound_answer_is_unknown(shape):
    si = Platform()

    def bad(entities):
        rows = [SimpleNamespace(privId=PRIV, isGranted=False)]
        if shape == "missing":
            rows = []
        if shape == "duplicate":
            rows *= 2
        if shape == "non_bool":
            rows = [SimpleNamespace(privId=PRIV, isGranted=0)]
        obj = vim.VirtualMachine("vm-OTHER", si._stub) if shape == "wrong_entity" else entities[0]
        return [SimpleNamespace(entity=obj, privAvailability=rows)]

    si.answer = bad
    r = report(si)
    assert r["effective_access"]["privileges"][PRIV] == "unknown"
    assert r["reason_code"] == "incomplete_or_misbound_privilege_response"


def test_direct_esxi_is_capability_unknown_without_vcenter_method():
    si = Platform()
    si.content.about.apiType = "HostAgent"
    r = report(si)
    assert r["reason_code"] == "vcenter_only_capability"
    assert not si.calls


def test_expected_vcenter_mismatch_stops_query():
    si = Platform()
    r = report(si, expected_vcenter_uuid="22222222-2222-4222-8222-222222222222")
    assert r["reason_code"] == "vcenter_identity_mismatch"
    assert not si.calls


def test_no_permission_keeps_fault_and_stops_no_retry():
    si = Platform()

    def refused(**kwargs):
        si.calls.append(("refused",))
        raise vim.fault.NoPermission(msg="password=PRIVATE-ERROR-SENTINEL")

    si.manager.SessionIsActive = refused
    r = report(si)
    assert r["reason_code"] == "no_permission"
    assert si.calls == [("refused",)]
    assert r["effective_access"]["privileges"][PRIV] == "unknown"
    assert "PRIVATE-ERROR-SENTINEL" not in str(r)


def test_enumeration_preserves_defining_parent_and_never_infers_group_membership():
    r = report(Platform())
    rows = r["permission_enumeration"]["rows"]
    assert rows[0]["defined_on"] == {"type": "Folder", "id": "group-v1"}
    assert rows[0]["propagate"] is True and rows[0]["group"] is False
    assert r["permission_enumeration"]["coverage"] == "caller_visible_only"
    assert r["identity_provider"]["status"] == "unknown"
    assert r["management_exposure"]["global_exposure"] == "unknown"
    assert SECRET not in str(r) and "PRIVATE-OBJECT-NAME-SENTINEL" not in str(r)


def test_changed_current_session_is_unknown():
    si = Platform()
    original = si.privileges

    def changed(**kwargs):
        result = original(**kwargs)
        si.manager.currentSession = SimpleNamespace(key="REPLACED-SECRET", userName="operator")
        return result

    si.auth.HasPrivilegeOnEntities = changed
    r = report(si)
    assert r["reason_code"] == "current_session_changed"
    assert r["effective_access"]["privileges"][PRIV] == "unknown"
    assert "REPLACED-SECRET" not in str(r)


@pytest.mark.parametrize(
    "change",
    [
        {"entity_type": "Unsupported"},
        {"entity_id": "https://private.invalid"},
        {"privileges": []},
        {"privileges": ["password=PRIVATE-SENTINEL"]},
    ],
)
def test_request_shape_fails_before_io(change):
    args = dict(entity_type="VirtualMachine", entity_id="vm-42", privileges=[PRIV])
    args.update(change)
    with pytest.raises(access.SecurityAccessError) as exc:
        access.validate_request(**args)
    assert "PRIVATE-SENTINEL" not in str(exc.value)


def test_enumeration_refusal_keeps_independent_validated_object_fact():
    si = Platform()

    def refused(**kwargs):
        si.calls.append(("enumeration-refused",))
        raise vim.fault.NoPermission(msg="password=PRIVATE-ENUM-SENTINEL")

    si.auth.RetrieveEntityPermissions = refused
    result = report(si)
    assert result["effective_access"]["status"] == "observed"
    assert result["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert result["session"]["status"] == "validated"
    assert result["permission_enumeration"]["status"] == "unknown"
    assert result["permission_enumeration"]["reason_code"] == "no_permission"
    assert "error" in result
    assert si.calls[-1] == ("enumeration-refused",)
    assert "PRIVATE-ENUM-SENTINEL" not in str(result)


@pytest.mark.parametrize("change", ["expired", "subject", "key"])
def test_enumeration_window_change_keeps_earlier_object_facts_only(change):
    si = Platform()
    original = si.enumerate

    def changed(**kwargs):
        values = original(**kwargs)
        if change == "expired":
            si.active = [False]
        else:
            si.manager.currentSession = SimpleNamespace(
                key="REPLACED-SECRET" if change == "key" else SECRET,
                userName="another-user" if change == "subject" else "operator",
            )
        return values

    si.auth.RetrieveEntityPermissions = changed
    result = report(si)
    assert result["effective_access"]["status"] == "observed"
    assert result["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert result["session"]["scope"] == "effective_access_window"
    assert result["permission_enumeration"]["status"] == "unknown"
    assert result["permission_enumeration"]["rows"] == []
    assert result["permission_enumeration"]["role_definitions"] == []
    assert result["permission_enumeration"]["reason_code"] == (
        "session_not_active" if change == "expired" else "current_session_changed"
    )
    assert result["reason_code"] == "permission_enumeration_incomplete"
    assert "error" in result
    assert "REPLACED-SECRET" not in str(result)


def test_long_distinct_subjects_keep_distinct_exact_bindings():
    bindings = []
    for user in ["u" * 210 + "A", "u" * 210 + "B"]:
        si = Platform()
        si.session.userName = user
        si.manager.SessionIsActive = lambda **kwargs: True
        value = report(si, expected_subject=user)
        assert value["effective_access"]["status"] == "observed"
        bindings.append(value["binding"])
    assert bindings[0] != bindings[1]


@pytest.mark.parametrize("suffix", [1, 2, 3, 4])
def test_plugin_role_privileges_with_hyphens_keep_object_result(suffix):
    si = Platform()
    privilege = f"Global.com.vmware.vcops.GeneralUser-{suffix}"
    si.auth.roleList[0].privilege = [PRIV, privilege]
    result = report(si)
    assert result["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
    assert result["permission_enumeration"]["status"] == "observed"
    definition = result["permission_enumeration"]["role_definitions"][0]
    assert definition["privileges"] == [PRIV, privilege]


@pytest.mark.parametrize("privilege", ["Global..View", "Global.View\n", "Global.View;bad",
                                      "Global.-View", "Global.View-", "Global.View/Other"])
def test_malformed_role_privilege_never_becomes_observed(privilege):
    si = Platform()
    si.auth.roleList[0].privilege = [privilege]
    result = report(si)
    assert result["permission_enumeration"]["status"] == "unknown"
    assert result["effective_access"]["privileges"][PRIV] == "not_granted_on_entity"
