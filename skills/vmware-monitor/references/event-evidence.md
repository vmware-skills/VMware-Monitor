# Typed event evidence

`get_events` also returns `event_id` (vCenter Event.key), `event_time_utc` and
`event_time_basis`, `entity_ref` (reported object ID/type/name), and `event_details`.
Permission details retain principal, role/previous-role IDs and propagation flags;
logon records retain the reported peer IP. A peer can be a proxy.

These are projections of existing event data objects. Missing IDs/objects stay null;
naive createdTime values have an unknown UTC basis. Object references supply local
managed-object IDs without extra property reads. `time` remains the source rendering.

For security observations query an explicit start/end window, `severity=info` and
`include_routine=true`. Preserve `read_truncated`, routine counts and source window.
Then pass the returned JSON to Harden `report security-events`; references to SSH
and lockdown events use exact EventEx.eventTypeId values. PermissionAddedEvent carries
a RoleEventArgument, not a top-level roleId. Administrator-role classification needs
an explicit role-ID context. A failed logon records a failure, with security intent unknown.

Contracts: [EventEx](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.EventEx.html),
[PermissionAddedEvent](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.PermissionAddedEvent.html),
[BadUsernameSessionEvent](https://developer.broadcom.com/xapis/vsphere-web-services-api/latest/vim.event.BadUsernameSessionEvent.html),
[VMware8.0.3 event reference](https://github.com/vmware/vcf-security-and-compliance-guidelines/blob/c9bb52cc8caccb96520a036fb6d7af7cf8398d20/features-capabilities/logging/8.0/vmware-vcenter-80-audit-events.md).
