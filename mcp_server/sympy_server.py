#!/usr/bin/env python3
"""
MCP Server for SymPy symbolic reasoning.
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
    from sympy_reasoner import SymPyReasoner
except ImportError:
    # Fallback if import fails
    class SymPyReasoner:
        def solve_expression(self, expression: str) -> str:
            return f"SymPy not available: {expression}"
        
        def simplify_expression(self, expression: str) -> str:
            return f"SymPy not available: {expression}"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sympy-mcp-server")

server = Server("sympy-reasoner")
reasoner = SymPyReasoner()

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available SymPy tools."""
    return [
        types.Tool(
            name="solve_equation",
            description="Solve mathematical equations using SymPy",
            inputSchema={
                "type": "object",
                "properties": {
                    "equation": {
                        "type": "string",
                        "description": "Mathematical equation to solve (e.g., 'x**2 - 4 = 0')"
                    }
                },
                "required": ["equation"]
            }
        ),
        types.Tool(
            name="simplify_expression",
            description="Simplify mathematical expressions using SymPy",
            inputSchema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Mathematical expression to simplify (e.g., '(x+1)**2')"
                    }
                },
                "required": ["expression"]
            }
        ),
        types.Tool(
            name="calculus_operation",
            description="Perform calculus operations (differentiation, integration)",
            inputSchema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Mathematical expression"
                    },
                    "operation": {
                        "type": "string",
                        "enum": ["differentiate", "integrate"],
                        "description": "Type of calculus operation"
                    },
                    "variable": {
                        "type": "string",
                        "description": "Variable to operate on (default: x)",
                        "default": "x"
                    }
                },
                "required": ["expression", "operation"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    """Handle tool calls for SymPy operations."""
    try:
        if name == "solve_equation":
            equation = arguments.get("equation", "")
            result = reasoner.solve_expression(equation)
            return [types.TextContent(type="text", text=str(result))]
        
        elif name == "simplify_expression":
            expression = arguments.get("expression", "")
            result = reasoner.simplify_expression(expression)
            return [types.TextContent(type="text", text=str(result))]
        
        elif name == "calculus_operation":
            expression = arguments.get("expression", "")
            operation = arguments.get("operation", "differentiate")
            variable = arguments.get("variable", "x")
            
            # Import sympy for calculus operations
            try:
                import sympy as sp
                expr = sp.sympify(expression)
                var = sp.Symbol(variable)
                
                if operation == "differentiate":
                    result = sp.diff(expr, var)
                elif operation == "integrate":
                    result = sp.integrate(expr, var)
                else:
                    result = f"Unknown operation: {operation}"
                
                return [types.TextContent(type="text", text=str(result))]
            
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error in calculus operation: {str(e)}")]
        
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
                server_name="sympy-reasoner",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())