"""Read-only HyperArmor deployment summary MCP tool."""

from vmware_policy import report_tool_failure, vmware_tool

from vmware_monitor.mcp_server.server import _catch_tool_errors, mcp
from vmware_monitor.ops.hyperarmor import SummaryError, bind_console, fetch_summary


@mcp.tool(
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    }
)
@_catch_tool_errors
@bind_console
@vmware_tool(risk_level="low")
def get_hyperarmor_deployment_summary(target: str) -> dict:
    """Read a stored HyperArmor deployment snapshot.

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
