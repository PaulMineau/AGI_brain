#!/usr/bin/env python3
"""
SymPy-based Mathematical Symbolic Reasoner
Uses SymPy for symbolic mathematics and algebraic reasoning
"""

import sympy as sp
import re
from typing import Dict, Any, List
from .base_reasoner import BaseSymbolicReasoner

class SymPyReasoner(BaseSymbolicReasoner):
    """SymPy-based symbolic math reasoner"""
    
    def __init__(self):
        super().__init__("SymPy")
        
    def get_capabilities(self) -> List[str]:
        return [
            "algebraic_manipulation",
            "equation_solving",
            "calculus_operations",
            "symbolic_differentiation",
            "symbolic_integration",
            "matrix_operations",
            "polynomial_factorization",
            "limit_evaluation"
        ]
    
    def reason(self, problem: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform symbolic mathematical reasoning"""
        reasoning_steps = []
        
        try:
            # Parse mathematical expressions from the problem
            expressions = self.extract_math_expressions(problem)
            reasoning_steps.append(f"Extracted {len(expressions)} mathematical expressions")
            
            if not expressions:
                # Try to interpret the problem as a general math query
                result = self.interpret_math_problem(problem)
                reasoning_steps.append("Interpreted as general mathematical problem")
            else:
                # Process mathematical expressions
                result = self.process_expressions(expressions)
                reasoning_steps.append("Processed symbolic expressions")
            
            confidence = 0.9 if result else 0.2
            
            return self.format_result(result, reasoning_steps, confidence)
            
        except Exception as e:
            return self.format_result(
                f"SymPy error: {str(e)}",
                reasoning_steps + [f"Error during symbolic computation: {str(e)}"],
                confidence=0.0
            )
    
    def extract_math_expressions(self, problem: str) -> List[str]:
        """Extract mathematical expressions from text"""
        # Look for common mathematical patterns
        patterns = [
            r'[a-zA-Z]+\s*=\s*[0-9a-zA-Z+\-*/()^.]+',  # equations
            r'[0-9a-zA-Z+\-*/()^.]+\s*=\s*[0-9a-zA-Z+\-*/()^.]+',  # equations
            r'\b(?:solve|differentiate|integrate|factor|expand)\s+[a-zA-Z0-9+\-*/()^.]+',  # operations
            r'[a-zA-Z]+\([a-zA-Z0-9+\-*/(),\s]+\)',  # functions
        ]
        
        expressions = []
        for pattern in patterns:
            matches = re.findall(pattern, problem, re.IGNORECASE)
            expressions.extend(matches)
        
        return expressions
    
    def interpret_math_problem(self, problem: str) -> Dict[str, Any]:
        """Interpret and solve general math problems"""
        problem_lower = problem.lower()
        
        # Define symbolic variables
        x, y, z, t = sp.symbols('x y z t')
        a, b, c = sp.symbols('a b c')
        
        results = {}
        
        # Calculus problems
        if 'derivative' in problem_lower or 'differentiate' in problem_lower:
            if 'x^2' in problem or 'x**2' in problem:
                expr = x**2
                result = sp.diff(expr, x)
                results['derivative'] = str(result)
            elif 'sin(x)' in problem:
                expr = sp.sin(x)
                result = sp.diff(expr, x)
                results['derivative'] = str(result)
        
        # Integration
        if 'integral' in problem_lower or 'integrate' in problem_lower:
            if 'x^2' in problem or 'x**2' in problem:
                expr = x**2
                result = sp.integrate(expr, x)
                results['integral'] = str(result)
        
        # Equation solving
        if 'solve' in problem_lower:
            if 'x^2 - 4 = 0' in problem or 'x**2 - 4 = 0' in problem:
                eq = sp.Eq(x**2 - 4, 0)
                result = sp.solve(eq, x)
                results['solutions'] = [str(sol) for sol in result]
            elif 'quadratic' in problem_lower:
                # General quadratic ax^2 + bx + c = 0
                eq = a*x**2 + b*x + c
                result = sp.solve(eq, x)
                results['quadratic_formula'] = [str(sol) for sol in result]
        
        # Factorization
        if 'factor' in problem_lower:
            if 'x^2 - 4' in problem:
                expr = x**2 - 4
                result = sp.factor(expr)
                results['factored'] = str(result)
        
        # Limits
        if 'limit' in problem_lower:
            if 'sin(x)/x' in problem and 'x->0' in problem:
                expr = sp.sin(x)/x
                result = sp.limit(expr, x, 0)
                results['limit'] = str(result)
        
        return results if results else {"message": "Could not interpret mathematical problem"}
    
    def process_expressions(self, expressions: List[str]) -> Dict[str, Any]:
        """Process extracted mathematical expressions"""
        results = {}
        
        for i, expr_str in enumerate(expressions):
            try:
                # Try to parse as SymPy expression
                if '=' in expr_str:
                    # Equation
                    left, right = expr_str.split('=', 1)
                    left_expr = sp.sympify(left.strip())
                    right_expr = sp.sympify(right.strip())
                    eq = sp.Eq(left_expr, right_expr)
                    
                    # Try to solve
                    variables = list(eq.free_symbols)
                    if variables:
                        solutions = sp.solve(eq, variables[0])
                        results[f'equation_{i+1}'] = {
                            'equation': str(eq),
                            'solutions': [str(sol) for sol in solutions]
                        }
                else:
                    # Expression
                    expr = sp.sympify(expr_str)
                    
                    # Perform various operations
                    simplified = sp.simplify(expr)
                    expanded = sp.expand(expr)
                    factored = sp.factor(expr) if expr.is_polynomial() else expr
                    
                    results[f'expression_{i+1}'] = {
                        'original': str(expr),
                        'simplified': str(simplified),
                        'expanded': str(expanded),
                        'factored': str(factored)
                    }
                    
            except Exception as e:
                results[f'expression_{i+1}_error'] = str(e)
        
        return results
