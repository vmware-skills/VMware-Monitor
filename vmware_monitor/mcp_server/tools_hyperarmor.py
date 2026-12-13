"""Read-only HyperArmor deployment summary MCP tool."""

import functools

from vmware_policy import report_tool_failure, vmware_tool
from mcp.server.fastmcp.exceptions import ToolError

from vmware_monitor.mcp_server.server import _catch_tool_errors, mcp
from vmware_monitor.ops.hyperarmor import SummaryError, bind_console, fetch_summary


def _fixed_error_codes(fn):
    """Return bind-stage HyperArmor failures as fixed codes.

    ``bind_console`` runs outside ``vmware_tool``: its invalid-alias error is
    raised before the tool body and would otherwise reach the MCP client as
    free-form exception text. Catching only ``SummaryError`` keeps an authored
    policy ``ValueError`` from being relabelled as a configuration failure.
    """

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except SummaryError as exc:
            # Binding precedes the Policy call, so no audit failure sink is
            # active yet. The SDK exception marks the native MCP frame failed.
            raise ToolError(exc.code) from None

    return wrapper


@mcp.tool(
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    }
)
@_fixed_error_codes
@bind_console
@_catch_tool_errors
@vmware_tool(risk_level="low")
def get_hyperarmor_deployment_summary(target: str) -> dict:
    """[READ] Read a stored HyperArmor deployment snapshot.

    Args:
        target: Explicit configured HyperArmor Console alias.
    """
    try:
        return fetch_summary(target)
    except SummaryError as exc:
        report_tool_failure(exc.code)
        return {"error": exc.code}
    except (ValueError, OSError):
        report_tool_failure("HyperArmor summary unavailable")
        return {"error": "INVALID_CONFIGURATION"}
