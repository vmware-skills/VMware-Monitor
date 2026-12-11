from types import SimpleNamespace as NS
from vmware_monitor.ops import health, cluster_summary
from vmware_monitor.ops._event_shapes import _event_severity

def test_successful_drs_is_info_but_rule_violation_stays_warning():
    assert _event_severity(NS(), 'vim.event.DrsVmMigratedEvent', {}) == 'info'
    assert _event_severity(NS(), 'vim.event.DrsSoftRuleViolationEvent', {}) == 'warning'

def test_event_host_and_missing_vm_name_fallback():
    assert health._get_event_entity(NS(vm=NS(name=None), host=NS(name='esx-test'))) == 'esx-test'
    assert health._get_event_entity(NS()) is None

def test_thin_overcommit_alone_does_not_warn():
    assert cluster_summary._datastore_pct({'summary.capacity':100, 'summary.freeSpace':60, 'summary.uncommitted':200}) is None
    assert cluster_summary._datastore_pct({'summary.capacity':100, 'summary.freeSpace':10, 'summary.uncommitted':0}) == 90
    assert cluster_summary._datastore_pct({'summary.capacity':100}) is None

def test_event_cli_shows_object(monkeypatch):
    from vmware_monitor import cli
    from rich.console import Console
    from io import StringIO
    output=StringIO()
    monkeypatch.setattr(cli, 'console', Console(file=output, width=180))
    monkeypatch.setattr(cli, '_get_connection', lambda *a: (None, None, 'synthetic'))
    monkeypatch.setattr(cli._audit, 'log_query', lambda **kw: None)
    monkeypatch.setattr(health, 'get_recent_events', lambda *a, **kw: {'items':[{'severity':'warning','time':'2026-12-11','event_type':'esx.problem.test','entity_name':'esx-test','message':'NIC down'}]})
    cli.health_events.__wrapped__(hours=24, severity='warning', target=None, config=None, start=None, end=None, include_routine=False)
    assert 'esx-test' in output.getvalue() and 'Object' in output.getvalue()
