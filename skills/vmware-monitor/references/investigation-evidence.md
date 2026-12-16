# Investigation time and source contract

Freeze one target and an inclusive UTC data window before comparing sources.
Record each returned window separately from source observation time, retrieval
time and local evidence submission time. Query Aria `get_resource_metrics` with
absolute `begin_time_ms` and `end_time_ms` for a historical window. Its raw and
summary paths exclude neighbouring points outside those bounds and report
`excluded_outside_window`. Statistics describe returned rollup points, not a
continuous trace; keep leading/trailing coverage and pagination gaps explicit.

Clock skew requires comparable source and client clock readings taken around
the same call. A historical data-window end versus current system time measures
elapsed time, not clock skew. Do not invent an offset or second-level fetch
time: use an actual tool/host timestamp, otherwise record it as unknown.

Attribute every fact to the response containing it, naming skill, tool, exact
query and field. Calling two sources does not make every fact dual-source.
Monitor snapshot_count and Aria recommendation prose are different evidence;
a MOID present only in Aria properties must not be attributed to Monitor.

Monitor `get_alarms` describes currently active/triggered alarms. Aria current
alerts and resource state likewise do not prove a historical interval had no
alarms, resolved alerts or incidents. Use historical events with the requested
window and completeness evidence; otherwise retain the historical gap. Empty
current state and unknown condition_now are not evidence of historical health.

Debug evidence records `recorded_at` using its local submission clock.
`fetched_at_basis=caller_reported` means the supplied fetched_at is preserved,
without independent verification. When omitted, `fetched_at` falls back to the
submission time and is labelled `submission_time_fallback`; do not describe it
as the earlier source call time. Older evidence has null origin/recorded_at.
`time_source` names the actual clock supplying the recorded data timestamp, not
an inferred product name. Preserve the raw response and source-call range in
the investigation handoff; time and attribution statements remain claims until
checked against that record.

## Retained alerts and host source availability

Aria `list_alerts` reports `coverage.collection_scope=retained_alert_records`.
`active_only=false` removes the active-only selection; it does not query a
complete historical start/cancel event stream. `total`, `returned`, `truncated`
and `next_offset` describe pagination of the returned collection only. Its
retention window, historical completeness and cancellation-event completeness
remain unknown. A completed page walk or an empty result cannot close those
gaps. State only what the returned records show for the selected interval;
full historical coverage remains unknown, including when the one returned
record began before the interval. Start/update timestamps alone do not prove
that no cancellation occurred in the interval.

A tool missing from this host's exposed surface means it is unavailable to
this run, not that its product is absent from the environment. For example,
write “Log Insight is not connected to this run host; its log evidence is
unavailable here”, not “there is no Log Insight”. If configuration or inventory
establishes that the product exists, preserve that fact alongside the host
access gap. With no deployment evidence, deployment is unknown. Do not infer
installation, licensing, health or historical absence from a missing tool.
