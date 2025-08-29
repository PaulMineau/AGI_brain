#!/usr/bin/env python3
"""
Base Symbolic Reasoner Interface
"""

from abc import ABC, abstractmethod
import json
import time
from typing import Dict, Any, List

class BaseSymbolicReasoner(ABC):
    """Base class for all symbolic reasoners"""
    
    def __init__(self, name: str):
        self.name = name
        self.capabilities = []
        
    @abstractmethod
    def reason(self, problem: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform symbolic reasoning on the given problem"""
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """Return list of reasoning capabilities"""
        pass
    
    def format_result(self, result: Any, reasoning_steps: List[str] = None, 
                     confidence: float = 1.0) -> Dict[str, Any]:
        """Format reasoning result consistently"""
        return {
            "reasoner": self.name,
            "result": result,
            "reasoning_steps": reasoning_steps or [],
            "confidence": confidence,
            "timestamp": time.time()
        }
