"""
OpenClaims MCP Server Tools

All MCP tools for OpenClaims operations.
"""

from . import emit_claim
from . import query_claims
from . import get_claim_lifecycle
from . import get_claim_graph
from . import get_stats


# All available tools
ALL_TOOLS = [
    emit_claim.TOOL_SCHEMA,
    query_claims.TOOL_SCHEMA,
    get_claim_lifecycle.TOOL_SCHEMA,
    get_claim_graph.TOOL_SCHEMA,
    get_stats.TOOL_SCHEMA,
]


# Tool executors map
TOOL_EXECUTORS = {
    "emit_claim": emit_claim.execute,
    "query_claims": query_claims.execute,
    "get_claim_lifecycle": get_claim_lifecycle.execute,
    "get_claim_graph": get_claim_graph.execute,
    "get_stats": get_stats.execute,
}


def get_tool_schemas():
    """Get all tool schemas for MCP tools/list response."""
    return ALL_TOOLS


def execute_tool(tool_name: str, params: dict):
    """Execute a tool by name."""
    if tool_name not in TOOL_EXECUTORS:
        return {"error": f"Unknown tool: {tool_name}"}

    executor = TOOL_EXECUTORS[tool_name]
    return executor(params)
