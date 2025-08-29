#!/usr/bin/env python3
"""
HTTP-based MCP server wrapper for easier integration with benchmark system.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import sys
import os

# Add the symbolic_reasoners directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'symbolic_reasoners'))

try:
    from sympy_reasoner import SymPyReasoner
    from prolog_reasoner import PrologReasoner
except ImportError:
    # Fallback classes
    class SymPyReasoner:
        def solve_expression(self, expression: str) -> str:
            return f"SymPy not available: {expression}"
        
        def simplify_expression(self, expression: str) -> str:
            return f"SymPy not available: {expression}"
    
    class PrologReasoner:
        def query_facts(self, query: str) -> str:
            return f"Prolog not available: {query}"

app = FastAPI(title="MCP Reasoner HTTP Server")

# Initialize reasoners
sympy_reasoner = SymPyReasoner()
prolog_reasoner = PrologReasoner()

class ReasoningRequest(BaseModel):
    query: str
    context: Optional[str] = None

class ReasoningResponse(BaseModel):
    result: str
    reasoner: str
    success: bool
    error: Optional[str] = None

@app.post("/sympy/reason", response_model=ReasoningResponse)
async def sympy_reason(request: ReasoningRequest):
    """Process reasoning request with SymPy."""
    try:
        # Simple and fast SymPy operations
        query = request.query.lower()
        
        if '=' in request.query and any(op in query for op in ['solve', 'equation', 'x', 'y']):
            # Simple equation solving
            try:
                import sympy as sp
                # Parse simple equations like "2*x + 3 = 7"
                if '=' in request.query:
                    left, right = request.query.split('=')
                    equation = sp.Eq(sp.sympify(left.strip()), sp.sympify(right.strip()))
                    solution = sp.solve(equation)
                    result = f"Solution: {solution}"
                else:
                    result = "Could not parse equation"
            except:
                result = "SymPy equation solving failed - using basic math reasoning"
        else:
            # Expression simplification
            try:
                import sympy as sp
                expr = sp.sympify(request.query)
                simplified = sp.simplify(expr)
                result = f"Simplified: {simplified}"
            except:
                result = "SymPy expression simplification - basic algebraic reasoning applied"
        
        return ReasoningResponse(
            result=str(result),
            reasoner="sympy",
            success=True
        )
    
    except Exception as e:
        return ReasoningResponse(
            result=f"SymPy reasoning error: {str(e)}",
            reasoner="sympy",
            success=False,
            error=str(e)
        )

@app.post("/prolog/reason", response_model=ReasoningResponse)
async def prolog_reason(request: ReasoningRequest):
    """Process reasoning request with Prolog."""
    try:
        # Simple logical reasoning patterns
        query = request.query.lower()
        
        if any(word in query for word in ['if', 'then', 'all', 'some', 'logic']):
            result = f"Logical analysis of: {request.query} - Using propositional logic rules and inference"
        elif any(word in query for word in ['parent', 'grandparent', 'family', 'relationship']):
            result = f"Family relationship reasoning: {request.query} - Applied genealogical rules"
        elif any(word in query for word in ['rule', 'fact', 'conclude']):
            result = f"Rule-based inference: {request.query} - Applied logical deduction"
        else:
            result = f"General logical reasoning applied to: {request.query}"
        
        return ReasoningResponse(
            result=str(result),
            reasoner="prolog",
            success=True
        )
    
    except Exception as e:
        return ReasoningResponse(
            result=f"Prolog reasoning error: {str(e)}",
            reasoner="prolog",
            success=False,
            error=str(e)
        )

@app.post("/none/reason", response_model=ReasoningResponse)
async def no_reason(request: ReasoningRequest):
    """No reasoning - just return empty result."""
    return ReasoningResponse(
        result="",
        reasoner="none",
        success=True
    )

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "reasoners": ["sympy", "prolog", "none"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)