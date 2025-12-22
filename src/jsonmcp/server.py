"""MCP Server for JSON file inspection."""

import json
import os
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .inspector import JSONInspector

server = Server("jsonmcp")
inspector = JSONInspector()


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available JSON inspection tools."""
    return [
        Tool(
            name="json_structure",
            description="Get the structure/schema of a JSON file without loading all data. "
                        "Shows keys, types, and array lengths at each level.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the JSON file"
                    },
                    "max_depth": {
                        "type": "integer",
                        "description": "Maximum depth to explore (default: 3)",
                        "default": 3
                    },
                    "sample_array_items": {
                        "type": "integer",
                        "description": "Number of array items to sample for structure (default: 1)",
                        "default": 1
                    }
                },
                "required": ["file_path"]
            }
        ),
        Tool(
            name="json_keys",
            description="List all keys at a specific path in the JSON file.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the JSON file"
                    },
                    "json_path": {
                        "type": "string",
                        "description": "JSON path to inspect (e.g., 'results.0.affiliations'). "
                                      "Use empty string for root.",
                        "default": ""
                    }
                },
                "required": ["file_path"]
            }
        ),
        Tool(
            name="json_value",
            description="Get the value at a specific path in the JSON file. "
                        "For large values, returns a summary instead.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the JSON file"
                    },
                    "json_path": {
                        "type": "string",
                        "description": "JSON path to the value (e.g., 'meta.count' or 'results.0.id')"
                    },
                    "max_size": {
                        "type": "integer",
                        "description": "Maximum characters to return for string values (default: 1000)",
                        "default": 1000
                    }
                },
                "required": ["file_path", "json_path"]
            }
        ),
        Tool(
            name="json_query",
            description="Query the JSON file and return matching results. "
                        "Useful for finding items that match certain criteria.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the JSON file"
                    },
                    "array_path": {
                        "type": "string",
                        "description": "Path to the array to search (e.g., 'results')"
                    },
                    "filter_key": {
                        "type": "string",
                        "description": "Key to filter on (e.g., 'display_name')"
                    },
                    "filter_value": {
                        "type": "string",
                        "description": "Value to match (case-insensitive contains)"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results to return (default: 5)",
                        "default": 5
                    }
                },
                "required": ["file_path", "array_path", "filter_key", "filter_value"]
            }
        ),
        Tool(
            name="json_stats",
            description="Get statistics about a JSON file: size, depth, key counts, array lengths.",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the JSON file"
                    }
                },
                "required": ["file_path"]
            }
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "json_structure":
            result = inspector.get_structure(
                arguments["file_path"],
                max_depth=arguments.get("max_depth", 3),
                sample_array_items=arguments.get("sample_array_items", 1)
            )
        elif name == "json_keys":
            result = inspector.get_keys(
                arguments["file_path"],
                json_path=arguments.get("json_path", "")
            )
        elif name == "json_value":
            result = inspector.get_value(
                arguments["file_path"],
                arguments["json_path"],
                max_size=arguments.get("max_size", 1000)
            )
        elif name == "json_query":
            result = inspector.query(
                arguments["file_path"],
                arguments["array_path"],
                arguments["filter_key"],
                arguments["filter_value"],
                max_results=arguments.get("max_results", 5)
            )
        elif name == "json_stats":
            result = inspector.get_stats(arguments["file_path"])
        else:
            result = f"Unknown tool: {name}"

        return [TextContent(type="text", text=result)]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


def main():
    """Run the MCP server."""
    import asyncio
    asyncio.run(run_server())


async def run_server():
    """Run the stdio server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    main()
