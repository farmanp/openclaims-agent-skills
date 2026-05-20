#!/usr/bin/env python3
"""
OpenClaims MCP Server

Exposes OpenClaims tools via MCP protocol over stdio.

Usage:
    python server.py [--db-path PATH]

The server communicates via JSON-RPC over stdio:
- Reads requests from stdin (one JSON object per line)
- Writes responses to stdout (one JSON object per line)
- Logs errors to stderr

Tools available:
- emit_claim: Create and persist a claim.emitted event
- query_claims: Search and filter claims
- get_claim_lifecycle: Show full event history for a claim
- get_claim_graph: Build graph representation for visualization
- get_stats: Get aggregation statistics
"""

import sys
import json
import argparse
from typing import Any, Dict

from tools import get_tool_schemas, execute_tool
from db import init_db


def handle_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process MCP request and return response.

    MCP Protocol Methods:
    - tools/list: Return available tools
    - tools/call: Execute a tool

    Args:
        request: MCP JSON-RPC request

    Returns:
        MCP JSON-RPC response
    """
    method = request.get("method")
    params = request.get("params", {})
    request_id = request.get("id")

    try:
        if method == "tools/list":
            # Return list of available tools
            tools = get_tool_schemas()
            result = {"tools": tools}

        elif method == "tools/call":
            # Execute a tool
            tool_name = params.get("name")
            tool_params = params.get("arguments", {})

            if not tool_name:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32602,
                        "message": "Missing tool name in tools/call request",
                    },
                }

            # Execute tool
            tool_result = execute_tool(tool_name, tool_params)

            # Check if tool returned an error
            if "error" in tool_result:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32000,
                        "message": tool_result["error"],
                        "data": tool_result,
                    },
                }

            # Format result as MCP response
            result = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(tool_result, indent=2),
                    }
                ]
            }

        elif method == "ping":
            # Health check
            result = {"status": "ok"}

        else:
            # Unknown method
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}",
                },
            }

        # Success response
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": result,
        }

    except Exception as e:
        # Internal error
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32603,
                "message": f"Internal error: {str(e)}",
            },
        }


def main():
    """Main MCP server loop."""
    parser = argparse.ArgumentParser(
        description="OpenClaims MCP Server - Expose OpenClaims tools via MCP protocol"
    )
    parser.add_argument(
        "--db-path",
        help="Path to SQLite database file (default: mcp-server/openclaims.db)",
    )
    args = parser.parse_args()

    # Initialize database
    try:
        db = init_db(args.db_path)
        print(f"✓ OpenClaims MCP Server started", file=sys.stderr)
        print(f"✓ Database: {db.db_path}", file=sys.stderr)
        print(f"✓ Listening on stdin for MCP requests...", file=sys.stderr)
    except Exception as e:
        print(f"✗ Failed to initialize database: {e}", file=sys.stderr)
        sys.exit(1)

    # Main server loop: read from stdin, write to stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            # Parse JSON-RPC request
            request = json.loads(line)

            # Handle request
            response = handle_request(request)

            # Write response to stdout
            print(json.dumps(response))
            sys.stdout.flush()

        except json.JSONDecodeError as e:
            # Invalid JSON
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32700,
                    "message": f"Parse error: {str(e)}",
                },
            }
            print(json.dumps(error_response))
            sys.stdout.flush()

        except Exception as e:
            # Unexpected error
            print(f"✗ Unexpected error: {e}", file=sys.stderr)
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}",
                },
            }
            print(json.dumps(error_response))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
