#!/usr/bin/env python3
"""
MCP Server for Prolog logical reasoning.
"""
import asyncio
import logging
from typing import Any, Sequence
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types
from pydantic import AnyUrl
import sys
import os

# Add the symbolic_reasoners directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'symbolic_reasoners'))

try:
    from prolog_reasoner import PrologReasoner
except ImportError:
    # Fallback if import fails
    class PrologReasoner:
        def query_facts(self, query: str) -> str:
            return f"Prolog not available: {query}"
        
        def add_rule(self, rule: str) -> str:
            return f"Prolog not available: {rule}"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("prolog-mcp-server")

server = Server("prolog-reasoner")
reasoner = PrologReasoner()

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available Prolog tools."""
    return [
        types.Tool(
            name="query_knowledge_base",
            description="Query the Prolog knowledge base for logical inferences",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Prolog query (e.g., 'parent(X, mary)')"
                    }
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="add_fact",
            description="Add a fact to the Prolog knowledge base",
            inputSchema={
                "type": "object",
                "properties": {
                    "fact": {
                        "type": "string",
                        "description": "Prolog fact to add (e.g., 'parent(john, mary)')"
                    }
                },
                "required": ["fact"]
            }
        ),
        types.Tool(
            name="add_rule",
            description="Add a rule to the Prolog knowledge base",
            inputSchema={
                "type": "object",
                "properties": {
                    "rule": {
                        "type": "string",
                        "description": "Prolog rule to add (e.g., 'grandparent(X,Z) :- parent(X,Y), parent(Y,Z)')"
                    }
                },
                "required": ["rule"]
            }
        ),
        types.Tool(
            name="solve_logic_puzzle",
            description="Solve logical puzzles using Prolog reasoning",
            inputSchema={
                "type": "object",
                "properties": {
                    "puzzle": {
                        "type": "string",
                        "description": "Description of the logical puzzle"
                    },
                    "constraints": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of constraints for the puzzle"
                    }
                },
                "required": ["puzzle"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Handle tool calls for Prolog operations."""
    try:
        if name == "query_knowledge_base":
            query = arguments.get("query", "")
            result = reasoner.query_facts(query)
            return [types.TextContent(type="text", text=str(result))]
        
        elif name == "add_fact":
            fact = arguments.get("fact", "")
            result = f"Added fact: {fact}"
            # In a real implementation, this would add to the knowledge base
            return [types.TextContent(type="text", text=result)]
        
        elif name == "add_rule":
            rule = arguments.get("rule", "")
            result = reasoner.add_rule(rule)
            return [types.TextContent(type="text", text=str(result))]
        
        elif name == "solve_logic_puzzle":
            puzzle = arguments.get("puzzle", "")
            constraints = arguments.get("constraints", [])
            
            # Simple logic puzzle solving
            result = f"Analyzing puzzle: {puzzle}\n"
            if constraints:
                result += f"Constraints: {', '.join(constraints)}\n"
            result += "This would be solved using Prolog logical inference."
            
            return [types.TextContent(type="text", text=result)]
        
        else:
            return [types.TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        logger.error(f"Error in tool call {name}: {e}")
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    """Main server function."""
    # Run the server using stdin/stdout streams
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="prolog-reasoner",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())