"""Local-only deployment report entry; do not import product configuration."""

from __future__ import annotations

import sys

from vmware_policy import cli_local


@cli_local("reads only local deployment evidence")
def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args in (["--help"], ["-h"]):
        print("Usage: vmware-monitor-deployment-check --manifest FILE [--format json|text]")
        print(
            "Read local deployment evidence. Actual checks require Policy >=1.27.0,<2.0."
        )
        return 0
    try:
        from vmware_policy.preflight import main as check
    except ImportError:
        print(
            "Deployment report support is unavailable. Install vmware-policy>=1.27.0,<2.0, "
            "then retry this local check.",
            file=sys.stderr,
        )
        return 2
    try:
        result = check(args, skill="monitor")
    except Exception:
        print(
            "Deployment check failed. Check the local input and Policy installation.",
            file=sys.stderr,
        )
        return 2
    if type(result) is not int or result not in (0, 1, 2):
        print(
            "Deployment check returned an unsupported result; inspect the Policy installation.",
            file=sys.stderr,
        )
        return 2
    return result


if __name__ == "__main__":
    raise SystemExit(main())
