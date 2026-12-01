"""Regression: an event naming an object type pyVmomi does not know fails the whole read.

Found 2026-11-30 on a production vCenter (pyVmomi 9.1.0.0, monitor 2.6.2):
``get_events`` failed on every call whose window held a Content Library event,
about one call in three over two weeks. The server log showed the chain::

    KeyError: ('urn:vim25', 'ContentLibrary')   # GetWsdlType
    KeyError: 'ContentLibrary'                  # GuessWsdlType
    TypeError: ContentLibrary                   # SoapAdapter.EndElementHandler

Cause: ``EventEx.objectType`` is a ``vmodl.TypeName``, and vCenter fills it with
types pyVmomi has no definition for (``ContentLibrary``; pyvmomi#1016). The
deserializer raises on the one field, so the event history collector's whole
page is lost, and with it every event in the window. The fix registers the
unknown name as an opaque managed-object type and reads again.

The XML below has the shape of a collector page, not a captured payload. Each
test uses a fresh type name, because registration is process-wide.
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from pyVmomi import SoapAdapter, VmomiSupport, vim

from vmware_monitor.ops import health

_PAGE = """<obj xmlns="urn:vim25" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" \
xmlns:xsd="http://www.w3.org/2001/XMLSchema" versionId="8.0.3.0" xsi:type="ArrayOfEvent">
<Event xsi:type="EventEx"><key>2</key><chainId>2</chainId>\
<createdTime>2026-11-30T23:00:00Z</createdTime><userName>svc-library</userName>\
<fullFormattedMessage>Library item updated</fullFormattedMessage>\
<eventTypeId>com.example.library.ItemUpdated</eventTypeId><severity>warning</severity>\
<objectId>lib-1</objectId><objectType>{object_type}</objectType>\
<objectName>templates</objectName></Event>
<Event xsi:type="UserLoginSessionEvent"><key>1</key><chainId>1</chainId>\
<createdTime>2026-11-30T22:59:00Z</createdTime><userName>root</userName>\
<fullFormattedMessage>User root logged in</fullFormattedMessage>\
<ipAddress>192.0.2.10</ipAddress><locale>en</locale><sessionId>s-1</sessionId></Event>
</obj>"""


def _fresh_name() -> str:
    return f"ProbeType{uuid.uuid4().hex}"


def _is_known(name: str) -> bool:
    try:
        VmomiSupport.GuessWsdlType(name)
    except KeyError:
        return False
    return True


def _deserialize(object_type: str) -> list:
    page = _PAGE.format(object_type=object_type)
    return list(SoapAdapter.Deserialize(page, vim.event.Event.Array))


def _chained_type_error(key_arg, text) -> TypeError:
    """A ``TypeError`` raised while handling ``KeyError(key_arg)``, as pyVmomi does."""
    try:
        try:
            raise KeyError(key_arg)
        except KeyError:
            raise TypeError(text)  # noqa: B904 - the implicit chain is the point
    except TypeError as exc:
        return exc


class _Collector:
    """``latestPage`` is whatever ``page()`` returns or raises; there is no older page."""

    def __init__(self, page) -> None:
        self._page = page
        self.destroyed = False

    def SetCollectorPageSize(self, maxCount):  # noqa: N802,N803 - pyVmomi names
        pass

    @property
    def latestPage(self):  # noqa: N802
        return self._page()

    def ResetCollector(self):  # noqa: N802
        pass

    def ReadPreviousEvents(self, maxCount):  # noqa: N802,N803
        return []

    def DestroyCollector(self):  # noqa: N802
        self.destroyed = True


class _Manager:
    def __init__(self, page) -> None:
        self._page = page
        self.collectors: list[_Collector] = []
        self.description = SimpleNamespace(eventInfo=[])

    def CreateCollectorForEvents(self, filter):  # noqa: N802,A002 - pyVmomi names
        collector = _Collector(self._page)
        self.collectors.append(collector)
        return collector


def _wire_manager(object_type: str) -> _Manager:
    """Each read deserializes the page the way pyVmomi does off the wire."""
    return _Manager(lambda: _deserialize(object_type))


def _failing_manager(make_error) -> _Manager:
    def page():
        raise make_error()

    return _Manager(page)


@pytest.mark.unit
def test_pyvmomi_itself_fails_the_page_on_an_unknown_object_type() -> None:
    """The failure is real in the installed pyVmomi, so the tests below are not vacuous."""
    name = _fresh_name()
    with pytest.raises(TypeError) as info:
        _deserialize(name)
    assert isinstance(info.value.__context__, KeyError)
    assert health._unresolvable_type_name(info.value) == name
    assert not _is_known(name)


@pytest.mark.unit
def test_the_page_is_read_whole_once_the_type_is_registered() -> None:
    name = _fresh_name()
    mgr = _wire_manager(name)
    read = health.read_events(mgr, filter_spec=None)
    assert [e.key for e in read.events] == [2, 1]
    library = read.events[0]
    assert library.fullFormattedMessage == "Library item updated"
    assert library.objectType._wsdlName == name
    assert library.objectName == "templates"
    assert read.truncated is False
    assert len(mgr.collectors) == 2, "one failed read, one re-read"
    assert all(c.destroyed for c in mgr.collectors)


@pytest.mark.unit
def test_a_later_read_does_not_fail_or_retry() -> None:
    name = _fresh_name()
    health.read_events(_wire_manager(name), filter_spec=None)
    mgr = _wire_manager(name)
    read = health.read_events(mgr, filter_spec=None)
    assert len(read.events) == 2 and len(mgr.collectors) == 1


@pytest.mark.unit
def test_get_events_answers_with_the_event_that_broke_it() -> None:
    name = _fresh_name()
    mgr = _wire_manager(name)
    si = SimpleNamespace(RetrieveContent=lambda: SimpleNamespace(eventManager=mgr))
    out = health.get_recent_events(si, hours=24, severity="warning",
                                   end="2026-12-01T00:00:00Z")
    rows = out["items"]
    assert [r["message"] for r in rows] == ["Library item updated"]
    assert rows[0]["event_type"] == "com.example.library.ItemUpdated"


@pytest.mark.unit
@pytest.mark.parametrize(
    "make_error",
    [
        pytest.param(lambda n: TypeError(n), id="no-KeyError-context"),
        pytest.param(lambda n: _chained_type_error("Other" + n, n), id="KeyError-names-another"),
        pytest.param(lambda n: _chained_type_error(n + " x", n + " x"), id="not-a-type-name"),
        pytest.param(lambda n: _chained_type_error(n + "\n", n + "\n"), id="trailing-newline"),
        pytest.param(lambda n: _chained_type_error(("urn:vim25", n), n), id="tuple-KeyError"),
    ],
)
def test_any_other_type_error_propagates_and_registers_nothing(make_error) -> None:
    name = _fresh_name()
    mgr = _failing_manager(lambda: make_error(name))
    with pytest.raises(TypeError):
        health.read_events(mgr, filter_spec=None)
    assert len(mgr.collectors) == 1, "retried a failure that is not an unknown type"
    assert mgr.collectors[0].destroyed
    assert not _is_known(name) and not _is_known(name.strip())


@pytest.mark.unit
def test_a_name_that_still_fails_after_registration_is_not_retried_again() -> None:
    name = _fresh_name()
    mgr = _failing_manager(lambda: _chained_type_error(name, name))
    with pytest.raises(TypeError):
        health.read_events(mgr, filter_spec=None)
    assert len(mgr.collectors) == 2
    assert all(c.destroyed for c in mgr.collectors)


@pytest.mark.unit
def test_the_number_of_names_retried_in_one_read_is_bounded() -> None:
    names: list[str] = []

    def make_error():
        names.append(_fresh_name())
        return _chained_type_error(names[-1], names[-1])

    mgr = _failing_manager(make_error)
    with pytest.raises(TypeError):
        health.read_events(mgr, filter_spec=None)
    assert len(mgr.collectors) == health._MAX_UNKNOWN_TYPES + 1
    assert sum(_is_known(n) for n in names) == health._MAX_UNKNOWN_TYPES


@pytest.mark.unit
def test_a_prefixed_type_name_is_recognised() -> None:
    name = _fresh_name()
    exc = _chained_type_error(name, f"vim25:{name}")
    assert health._unresolvable_type_name(exc) == name


@pytest.mark.unit
def test_registering_a_name_already_known_keeps_the_existing_type() -> None:
    name = _fresh_name()
    assert health._register_placeholder_type(name) is True
    first = VmomiSupport.GuessWsdlType(name)
    assert health._register_placeholder_type(name) is True
    assert VmomiSupport.GuessWsdlType(name) is first


@pytest.mark.unit
def test_a_vmodl_name_already_taken_is_not_overwritten(monkeypatch) -> None:
    name = _fresh_name()
    monkeypatch.setattr(VmomiSupport, "TypeDefExists", lambda vmodl_name: True)
    assert health._register_placeholder_type(name) is False
    assert not _is_known(name)
    mgr = _wire_manager(name)
    with pytest.raises(TypeError):
        health.read_events(mgr, filter_spec=None)
    assert len(mgr.collectors) == 1
