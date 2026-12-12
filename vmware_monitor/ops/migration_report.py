"""Offline HTML + CSV rendering for a migration assessment.

The report is written to a caller-named directory, never streamed into a chat.
HTML is self-contained (``BASE_CSS`` only, no scripts or external assets) and
every value that came from vSphere is escaped. CSV keeps unmeasured rows and
neutralises formula-leading cells so the file is safe to open in a spreadsheet.
"""

from __future__ import annotations

import csv
import html
import os
from datetime import datetime, timezone
from pathlib import Path

from vmware_policy.hostpaths import check_host_path

from vmware_monitor.ops._html_base import BASE_CSS

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

_EXTRA_CSS = """
.wrap{max-width:1180px}
.badge{display:inline-block;padding:2px 9px;border-radius:999px;font-size:11.5px;
  font-weight:700;letter-spacing:.04em;text-transform:uppercase;border:1px solid transparent}
.badge.ready{color:var(--ok);background:var(--ok-bg);border-color:color-mix(in srgb,var(--ok) 30%,transparent)}
.badge.unmeasured{color:var(--warn);background:var(--warn-bg);border-color:color-mix(in srgb,var(--warn) 30%,transparent)}
.badge.blocked{color:var(--crit);background:var(--crit-bg);border-color:color-mix(in srgb,var(--crit) 30%,transparent)}
table{width:100%;border-collapse:collapse;background:var(--surface);border:1px solid var(--border);
  border-radius:10px;overflow:hidden;margin:0 0 28px;box-shadow:var(--shadow);font-size:13.5px}
th{text-align:left;font-size:11px;letter-spacing:.07em;text-transform:uppercase;color:var(--faint);
  background:var(--surface-2);padding:9px 12px;border-bottom:1px solid var(--border)}
td{padding:9px 12px;border-bottom:1px solid var(--border);vertical-align:top}
td.mono{font-family:var(--mono);font-size:12.5px}
tr:last-child td{border-bottom:none}
.gaps{display:flex;flex-direction:column;gap:8px;margin-bottom:28px}
.gap{background:var(--surface);border:1px solid var(--border);border-left:3px solid var(--warn);
  border-radius:9px;padding:10px 14px}
.gap .k{font-family:var(--mono);font-size:12px;color:var(--warn);font-weight:600}
.gap .m{margin-top:2px;color:var(--muted);font-size:13.5px}
.notes{margin:0 0 28px;padding-left:22px;color:var(--muted);font-size:13.5px}
.notes li{margin:3px 0}
footer{margin-top:40px;color:var(--faint);font-size:12px;border-top:1px solid var(--border);padding-top:14px}
"""


def _esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _safe_cell(value):
    """Neutralise spreadsheet formulas while keeping real numbers numeric."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return value
    text = str(value)
    if text.startswith(_CSV_FORMULA_PREFIXES):
        return "'" + text
    return text


def _write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            writer.writerow([_safe_cell(cell) for cell in row])


def _envelope_items(assessment: dict, key: str) -> list[dict]:
    envelope = assessment.get(key)
    if not isinstance(envelope, dict):
        return []
    items = envelope.get("items")
    return items if isinstance(items, list) else []


def _gap_rows(assessment: dict) -> list[list]:
    rows = []
    for gap in assessment.get("coverage_gaps") or []:
        rows.append([gap.get("kind", ""), gap.get("message", ""), gap.get("affected")])
    return rows


def _wave_rows(assessment: dict) -> list[list]:
    rows = []
    for wave in _envelope_items(assessment, "waves"):
        rows.append(
            [
                wave.get("wave"),
                ", ".join(wave.get("members") or []),
                wave.get("vm_count"),
                wave.get("components"),
                wave.get("ready"),
                wave.get("unmeasured"),
                wave.get("blocked"),
                wave.get("attention"),
                wave.get("oversized"),
                wave.get("rationale"),
            ]
        )
    return rows


def _vm_csv_rows(assessment: dict) -> list[list]:
    rows = []
    for vm in _envelope_items(assessment, "vms"):
        rows.append(
            [
                vm.get("moid"),
                vm.get("name"),
                vm.get("readiness"),
                vm.get("cluster"),
                vm.get("host"),
                vm.get("power_state"),
                vm.get("cpus"),
                vm.get("memory_mb"),
                vm.get("guest_os"),
                vm.get("hardware_version"),
                vm.get("storage_committed_bytes"),
                vm.get("storage_uncommitted_bytes"),
                ", ".join(vm.get("datastores") or []),
                ", ".join(vm.get("networks") or []),
                vm.get("snapshot_count"),
                ", ".join(vm.get("blocker_kinds") or []),
                ", ".join(vm.get("attention_kinds") or []),
                ", ".join(vm.get("unmeasured_fields") or []),
                ", ".join(vm.get("usage_gaps") or []),
            ]
        )
    return rows


def write_report_files(assessment: dict, destination: str) -> dict:
    """Write the HTML summary and CSV tables; return the actual paths.

    ``destination`` is a directory on the server host. It is checked with
    :func:`vmware_policy.hostpaths.check_host_path` first, so a caller cannot
    point the report at the server's configuration, tokens or audit log.
    """
    check_host_path(destination)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    directory = Path(os.path.expanduser(destination))
    directory.mkdir(parents=True, exist_ok=True)

    files = {
        "html": directory / f"migration-assessment-{stamp}.html",
        "vms": directory / f"migration-vms-{stamp}.csv",
        "blockers": directory / f"migration-blockers-{stamp}.csv",
        "dependencies": directory / f"migration-dependencies-{stamp}.csv",
        "waves": directory / f"migration-waves-{stamp}.csv",
        "coverage_gaps": directory / f"migration-coverage-gaps-{stamp}.csv",
    }

    files["html"].write_text(render_html(assessment), encoding="utf-8")
    _write_csv(
        files["vms"],
        [
            "moid",
            "name",
            "readiness",
            "cluster",
            "host",
            "power_state",
            "cpus",
            "memory_mb",
            "guest_os",
            "hardware_version",
            "storage_committed_bytes",
            "storage_uncommitted_bytes",
            "datastores",
            "networks",
            "snapshot_count",
            "blocker_kinds",
            "attention_kinds",
            "unmeasured_fields",
            "usage_gaps",
        ],
        _vm_csv_rows(assessment),
    )
    _write_csv(
        files["blockers"],
        ["moid", "vm_name", "kind", "severity", "detail"],
        [
            [f.get("moid"), f.get("vm_name"), f.get("kind"), f.get("severity"), f.get("detail")]
            for f in _envelope_items(assessment, "blocker_findings")
        ],
    )
    _write_csv(
        files["dependencies"],
        ["kind", "name", "evidence_level", "members", "connects", "applied", "note"],
        [
            [
                g.get("kind"),
                g.get("name"),
                g.get("evidence_level"),
                ", ".join(g.get("members") or []),
                g.get("connects"),
                g.get("applied"),
                g.get("note"),
            ]
            for g in _envelope_items(assessment, "dependencies")
        ],
    )
    _write_csv(
        files["waves"],
        [
            "wave",
            "members",
            "vm_count",
            "components",
            "ready",
            "unmeasured",
            "blocked",
            "attention",
            "oversized",
            "rationale",
        ],
        _wave_rows(assessment),
    )
    _write_csv(files["coverage_gaps"], ["kind", "message", "affected"], _gap_rows(assessment))

    return {
        "destination": str(directory),
        "generated_at": assessment.get("generated_at"),
        "files": {name: str(path) for name, path in files.items()},
    }


def _summary_cards(summary: dict) -> str:
    cells = [
        ("VMs in scope", summary.get("vms_total", 0), ""),
        ("ready", summary.get("ready", 0), "ok"),
        ("unmeasured", summary.get("unmeasured", 0), "warn"),
        ("blocked", summary.get("blocked", 0), "crit"),
        ("waves", summary.get("wave_count", 0), ""),
        ("coverage gaps", summary.get("coverage_gaps", 0), "warn"),
    ]
    return "".join(
        f'<div class="cell"><div class="k">{_esc(label)}</div>'
        f'<div class="v {cls}">{_esc(value)}</div></div>'
        for label, value, cls in cells
    )


def _gap_section(assessment: dict) -> str:
    gaps = assessment.get("coverage_gaps") or []
    if not gaps:
        return ""
    rows = "".join(
        f'<div class="gap"><div class="k">{_esc(gap.get("kind"))}</div>'
        f'<div class="m">{_esc(gap.get("message"))}</div></div>'
        for gap in gaps
    )
    return f'<h2 class="section-label">Coverage gaps <span class="count">{len(gaps)}</span></h2><div class="gaps">{rows}</div>'


def _wave_table(assessment: dict) -> str:
    waves = _envelope_items(assessment, "waves")
    if not waves:
        return '<p class="stamp">No waves: the scope matched no VMs.</p>'
    rows = "".join(
        "<tr>"
        f'<td class="mono">{_esc(w.get("wave"))}</td>'
        f"<td>{_esc(', '.join(w.get('members') or []))}</td>"
        f"<td>{_esc(w.get('ready'))}</td><td>{_esc(w.get('unmeasured'))}</td>"
        f"<td>{_esc(w.get('blocked'))}</td>"
        f'<td class="mono">{_esc("yes" if w.get("oversized") else "no")}</td>'
        f"<td>{_esc(w.get('rationale'))}</td>"
        "</tr>"
        for w in waves
    )
    return (
        '<h2 class="section-label">Migration waves <span class="count">'
        f"{len(waves)}</span></h2>"
        "<table><thead><tr><th>#</th><th>VMs</th><th>Ready</th><th>Unmeasured</th>"
        "<th>Blocked</th><th>Oversized</th><th>Rationale</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _vm_table(assessment: dict) -> str:
    vms = _envelope_items(assessment, "vms")
    if not vms:
        return ""
    rows = "".join(
        "<tr>"
        f'<td class="mono">{_esc(vm.get("name"))}</td>'
        f'<td><span class="badge {_esc(vm.get("readiness"))}">{_esc(vm.get("readiness"))}</span></td>'
        f"<td>{_esc(vm.get('cluster'))}</td><td>{_esc(vm.get('cpus'))}</td>"
        f"<td>{_esc(vm.get('memory_mb'))}</td>"
        f"<td>{_esc(', '.join(vm.get('blocker_kinds') or []) or '—')}</td>"
        f"<td>{_esc(', '.join(vm.get('unmeasured_fields') or []) or '—')}</td>"
        "</tr>"
        for vm in vms
    )
    envelope = assessment.get("vms")
    total = envelope.get("total", len(vms)) if isinstance(envelope, dict) else len(vms)
    if total is None:
        total = len(vms)
    shown = f" (first {len(vms)} of {total})" if total != len(vms) else ""
    return (
        '<h2 class="section-label">Virtual machines'
        f'<span class="count">{_esc(str(total))}</span></h2>'
        f'<p class="stamp">Details shown{_esc(shown)}; the CSV contains the full set.</p>'
        "<table><thead><tr><th>Name</th><th>Readiness</th><th>Cluster</th><th>vCPU</th>"
        "<th>Memory MB</th><th>Blockers</th><th>Unmeasured fields</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def _dependency_table(assessment: dict) -> str:
    dependencies = _envelope_items(assessment, "dependencies")
    if not dependencies:
        return ""
    rows = "".join(
        "<tr>"
        f'<td class="mono">{_esc(g.get("kind"))}</td>'
        f"<td>{_esc(g.get('name'))}</td>"
        f"<td>{_esc(', '.join(g.get('members') or []))}</td>"
        f"<td>{_esc(g.get('evidence_level'))}</td>"
        f"<td>{_esc(g.get('connects'))}</td>"
        f"<td>{_esc(g.get('note'))}</td>"
        "</tr>"
        for g in dependencies
    )
    return (
        '<h2 class="section-label">Dependencies'
        f'<span class="count">{len(dependencies)}</span></h2>'
        "<table><thead><tr><th>Kind</th><th>Name</th><th>Members</th><th>Evidence</th>"
        f"<th>Connects</th><th>Note</th></tr></thead><tbody>{rows}</tbody></table>"
    )


def render_html(assessment: dict) -> str:
    """Render a self-contained summary page; every vSphere value is escaped."""
    target = assessment.get("target") or "vCenter"
    scope = assessment.get("scope") or {}
    summary = assessment.get("summary") or {}
    notes = assessment.get("notes") or []
    blocked = summary.get("blocked", 0)
    unmeasured = summary.get("unmeasured", 0)
    if blocked:
        status, status_class = f"{blocked} blocked", "crit"
    elif unmeasured:
        status, status_class = f"{unmeasured} unmeasured", "warn"
    else:
        status, status_class = "no blocker observed", "ok"

    detail_sections = ""
    if assessment.get("details_included"):
        detail_sections = _vm_table(assessment) + _dependency_table(assessment)

    notes_html = "".join(f"<li>{_esc(note)}</li>" for note in notes)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Migration assessment — {_esc(target)}</title>
<style>{BASE_CSS}{_EXTRA_CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <div class="eyebrow">vmware-monitor · read-only migration assessment</div>
  <h1>Migration assessment — <span class="vc">{_esc(target)}</span></h1>
  <div class="stamp">Generated {_esc(assessment.get("generated_at"))} · scope {_esc(scope.get("kind"))} {_esc(scope.get("value") or "")}</div>
  <div class="overall {status_class}"><span class="dot"></span>{_esc(status)}</div>
</header>
<div class="totals" style="--tc:6">{_summary_cards(summary)}</div>
<p class="stamp">{_esc(scope.get("note"))}</p>
<h2 class="section-label">Migration waves <span class="count">{_esc(summary.get("wave_count", 0))}</span></h2>
{_wave_table(assessment)}
{detail_sections}
{_gap_section(assessment)}
<h2 class="section-label">Method and limits</h2>
<ul class="notes">{notes_html}</ul>
<footer>This report describes configuration, not observed traffic, and does not execute a migration.
L1 dependency evidence only. Unmeasured fields are not a clean result.</footer>
</div>
</body>
</html>
"""
