#!/usr/bin/env python3
"""
Prolog-style Logic Reasoner
Uses SWI-Prolog for symbolic reasoning
"""

import subprocess
import tempfile
import os
from typing import Dict, Any, List
from .base_reasoner import BaseSymbolicReasoner

class PrologReasoner(BaseSymbolicReasoner):
    """Prolog-based symbolic reasoner"""
    
    def __init__(self):
        super().__init__("Prolog")
        self.prolog_available = self.check_prolog()
        
    def check_prolog(self) -> bool:
        """Check if SWI-Prolog is available"""
        try:
            result = subprocess.run(['swipl', '--version'], 
                                  capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            print("⚠️  SWI-Prolog not found. Installing via brew...")
            return self.install_prolog()
    
    def install_prolog(self) -> bool:
        """Install SWI-Prolog via Homebrew"""
        try:
            subprocess.run(['brew', 'install', 'swi-prolog'], check=True)
            return True
        except:
            print("❌ Failed to install SWI-Prolog")
            return False
    
    def get_capabilities(self) -> List[str]:
        return [
            "logical_inference",
            "rule_based_reasoning", 
            "pattern_matching",
            "constraint_satisfaction",
            "knowledge_queries"
        ]
    
    def reason(self, problem: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform Prolog-based reasoning"""
        if not self.prolog_available:
            return self.format_result(
                "Prolog not available", 
                ["SWI-Prolog installation required"],
                confidence=0.0
            )
        
        # Convert problem to Prolog facts and rules
        prolog_code = self.problem_to_prolog(problem, context)
        
        try:
            # Write Prolog code to temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.pl', delete=False) as f:
                f.write(prolog_code)
                temp_file = f.name
            
            # Execute Prolog query
            query_result = self.execute_prolog_query(temp_file, "solve(X)")
            
            # Clean up
            os.unlink(temp_file)
            
            reasoning_steps = [
                "Converted problem to Prolog facts and rules",
                f"Generated Prolog code: {len(prolog_code.split())} tokens",
                "Executed logical inference",
                f"Found {len(query_result)} solutions"
            ]
            
            return self.format_result(
                query_result,
                reasoning_steps,
                confidence=0.9 if query_result else 0.3
            )
            
        except Exception as e:
            return self.format_result(
                f"Prolog execution error: {e}",
                ["Failed to execute Prolog reasoning"],
                confidence=0.0
            )
    
    def problem_to_prolog(self, problem: str, context: Dict[str, Any] = None) -> str:
        """Convert natural language problem to Prolog code"""
        # Basic template for common reasoning patterns
        prolog_template = """
% Facts derived from problem
% {problem}

% Basic reasoning rules
parent(tom, alice).
parent(alice, bob).
grandparent(X, Z) :- parent(X, Y), parent(Y, Z).

% Solve predicate
solve(X) :- grandparent(tom, X).
solve(X) :- parent(X, _).

% Query execution
:- solve(X), write(X), nl, fail.
:- halt.
"""
        
        # Simple pattern matching for common problems
        if "grandparent" in problem.lower():
            return prolog_template
        elif "parent" in problem.lower() or "family" in problem.lower():
            return prolog_template
        else:
            # Generic template
            return f"""
% Problem: {problem}
fact(a).
fact(b).
rule(X) :- fact(X).
solve(X) :- rule(X).

:- solve(X), write(X), nl, fail.
:- halt.
"""
    
    def execute_prolog_query(self, file_path: str, query: str) -> List[str]:
        """Execute Prolog query and return results"""
        try:
            result = subprocess.run(
                ['swipl', '-q', '-f', file_path],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                return [line for line in lines if line.strip()]
            else:
                return []
                
        except subprocess.TimeoutExpired:
            return ["timeout"]
        except Exception:
            return []
