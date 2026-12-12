# HyperArmor Console deployment summary (optional, read-only)

`get_hyperarmor_deployment_summary` (CLI `vmware-monitor hyperarmor-summary --target <alias>`)
reads a stored deployment summary from one explicitly configured HyperArmor Console.
It does not contact vCenter or ESXi. It is independent of the vSphere `targets:` list.

## Configuration

```yaml
hyperarmor_consoles:
  lab-console:                        # the --target / MCP target value
    url: https://hyperarmor.example    # https only; no path, query, fragment or credentials
    ca_file: /path/to/hyperarmor-ca.pem
    token_env: HYPERARMOR_LAB_TOKEN    # env var holding the bearer token
    environment: lab                   # policy environment for this alias
```

- The alias must not match a `targets:` name (case-insensitive). A collision is
  rejected before any request, so a Console alias can never answer as a vCenter.
- An unknown alias, malformed configuration or missing/empty token fails closed
  without starting HTTP.
- `ca_file` must be an existing PEM file. TLS verification stays enabled, ambient
  proxy settings are ignored (`trust_env=False`), and redirects are refused.
- The bearer token is read at call time from `token_env`. It is never echoed in a
  result or error. Keep it in a 0600 `.env` or a secret manager, not `config.yaml`.
- `environment` is the policy label for this alias. The alias stays bound for the
  duration of the call, so policy and config lookups agree even if `config.yaml`
  changes mid-call.

## Fixed request

- Exactly one fixed route: `GET /api/v1/deployment/summary`; no user-supplied
  path, query or method.
- 15-second timeout, 1 MiB response cap, one request, no retry, no redirect.

## Output

- Counts only: totals for hypervisors, agent rollout, enrollment and inventory,
  plus `outOfScopeHypervisors`, `staleInventoryExcluded`, `asOf` and
  `inventoryFreshnessMinutes`. Per-console `rows` are dropped; per-row names are
  never returned.
- `summaryFreshness` is always `unknown`; `summaryAgeSeconds` is derived from the
  local clock versus `asOf`, and is `null` for a future timestamp.

## Errors

The MCP tool and CLI return fixed codes, never upstream response text:
`AUTHORIZATION_DENIED`, `SERVICE_ERROR`, `INVALID_RESPONSE`,
`RESPONSE_TOO_LARGE`, `TIMEOUT`, and `INVALID_CONFIGURATION` for a bad alias,
configuration or credential. The MCP result is `{"error": "<code>"}`; the CLI
prints the code to stderr and exits 1.

## Verification limit

Not validated against a real HyperArmor Console. Linux hosts, the stdio MCP
transport, a real CA chain and real Console responses are unverified; treat a
result as a local integration check, not production validation.
