#!/usr/bin/env python3
"""
FastAPI server for serving test cases and benchmark results.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import glob
from pathlib import Path
import ollama

app = FastAPI(title="Symbolic Reasoning Benchmark API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TestCase(BaseModel):
    id: str
    type: str
    question: str
    expected_answer: Optional[str] = None
    expected_reasoning: Optional[str] = None
    difficulty: str
    category: Optional[str] = None

class BenchmarkQuery(BaseModel):
    query: str
    model: str
    reasoner: str = "none"

class BenchmarkResult(BaseModel):
    test_id: str
    score: float
    model: str
    reasoner: str
    success: bool

# Global data storage
test_cases_data = {}
reasoners_config = []

def load_test_cases():
    """Load test cases from JSON file."""
    global test_cases_data
    try:
        with open("benchmarks/test_cases.json", "r") as f:
            test_cases_data = json.load(f)
    except FileNotFoundError:
        test_cases_data = {}

def load_reasoners_config():
    """Load reasoners configuration."""
    global reasoners_config
    try:
        with open("reasoners_config.json", "r") as f:
            reasoners_config = json.load(f)
    except FileNotFoundError:
        reasoners_config = [
            {"name": "none", "description": "No reasoner", "enabled": True},
            {"name": "sympy", "description": "SymPy mathematical reasoner", "enabled": True},
            {"name": "prolog", "description": "Prolog logical reasoner", "enabled": True}
        ]

# Load data on startup
load_test_cases()
load_reasoners_config()

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Symbolic Reasoning Benchmark API", "version": "1.0.0"}

@app.get("/test-cases", response_model=Dict[str, List[TestCase]])
async def get_test_cases():
    """Get all test cases."""
    return test_cases_data

@app.get("/test-cases/{category}")
async def get_test_cases_by_category(category: str):
    """Get test cases by category."""
    if category not in test_cases_data:
        raise HTTPException(status_code=404, detail=f"Category {category} not found")
    return {category: test_cases_data[category]}

@app.post("/test-cases/{category}")
async def add_test_case(category: str, test_case: TestCase):
    """Add a new test case to a category."""
    if category not in test_cases_data:
        test_cases_data[category] = []
    
    # Check if test case ID already exists
    existing_ids = {tc["id"] for tc in test_cases_data[category]}
    if test_case.id in existing_ids:
        raise HTTPException(status_code=400, detail=f"Test case ID {test_case.id} already exists")
    
    test_case_dict = test_case.dict()
    test_case_dict["category"] = category
    test_cases_data[category].append(test_case_dict)
    
    # Save to file
    with open("benchmarks/test_cases.json", "w") as f:
        json.dump(test_cases_data, f, indent=2)
    
    return {"message": "Test case added successfully", "test_case": test_case_dict}

@app.get("/models")
async def get_available_models():
    """Get available Ollama models."""
    try:
        models = ollama.list()
        return {"models": [model.model for model in models.models]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting models: {str(e)}")

@app.get("/reasoners")
async def get_reasoners():
    """Get available reasoners."""
    return {"reasoners": reasoners_config}

@app.post("/reasoners/search")
async def search_reasoners(query: str):
    """Search for reasoners based on query."""
    # Simple search implementation
    query_lower = query.lower()
    matching_reasoners = []
    
    for reasoner in reasoners_config:
        if (query_lower in reasoner["name"].lower() or 
            query_lower in reasoner["description"].lower()):
            matching_reasoners.append(reasoner)
    
    # Add some mock reasoners for demonstration
    if "symbolic" in query_lower or "math" in query_lower:
        matching_reasoners.extend([
            {"name": "z3", "description": "Z3 SMT solver", "enabled": False},
            {"name": "sage", "description": "SageMath computer algebra", "enabled": False}
        ])
    
    if "logic" in query_lower:
        matching_reasoners.extend([
            {"name": "lean", "description": "Lean theorem prover", "enabled": False},
            {"name": "coq", "description": "Coq proof assistant", "enabled": False}
        ])
    
    return {"reasoners": matching_reasoners}

@app.post("/reasoners/enable")
async def enable_reasoner(reasoner_name: str):
    """Enable a reasoner."""
    global reasoners_config
    
    # Find and enable the reasoner
    found = False
    for reasoner in reasoners_config:
        if reasoner["name"] == reasoner_name:
            reasoner["enabled"] = True
            found = True
            break
    
    if not found:
        # Add new reasoner
        reasoners_config.append({
            "name": reasoner_name,
            "description": f"{reasoner_name} reasoner",
            "enabled": True
        })
    
    # Save configuration
    with open("reasoners_config.json", "w") as f:
        json.dump(reasoners_config, f, indent=2)
    
    return {"message": f"Reasoner {reasoner_name} enabled"}

@app.get("/benchmark-results")
async def get_benchmark_results():
    """Get latest benchmark results."""
    try:
        # Find the most recent results file
        results_files = glob.glob("results/benchmark_results_*.json")
        if not results_files:
            return {"message": "No benchmark results found"}
        
        latest_file = max(results_files)
        with open(latest_file, "r") as f:
            results = json.load(f)
        
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading results: {str(e)}")

@app.get("/benchmark-results/summary")
async def get_benchmark_summary():
    """Get benchmark results summary."""
    try:
        results_files = glob.glob("results/benchmark_results_*.json")
        if not results_files:
            return {"message": "No benchmark results found"}
        
        latest_file = max(results_files)
        with open(latest_file, "r") as f:
            results = json.load(f)
        
        return results.get("summary", {})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading summary: {str(e)}")

@app.get("/benchmark-results/history")
async def get_benchmark_history():
    """Get historical benchmark results."""
    try:
        results_files = sorted(glob.glob("results/benchmark_results_*.json"))
        history = []
        
        for file_path in results_files:
            with open(file_path, "r") as f:
                data = json.load(f)
                summary = data.get("summary", {}).get("overall", {})
                history.append({
                    "timestamp": data.get("timestamp"),
                    "file": Path(file_path).name,
                    "total_tests": summary.get("total_tests", 0),
                    "average_score": summary.get("average_score", 0),
                    "success_rate": summary.get("success_rate", 0)
                })
        
        return {"history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error loading history: {str(e)}")

@app.post("/benchmark/run")
async def run_benchmark_test(query: BenchmarkQuery):
    """Run a single benchmark test."""
    try:
        # Import here to avoid circular imports
        from benchmark_runner import BenchmarkRunner
        
        runner = BenchmarkRunner()
        
        # Create a temporary test case
        temp_test = {
            "id": "temp_test",
            "type": "user_query",
            "question": query.query,
            "category": "user_tests",
            "difficulty": "unknown"
        }
        
        # Run the test
        response = runner.query_ollama_with_reasoner(
            query.model, query.query, query.reasoner
        )
        
        evaluation = runner.evaluate_answer(temp_test, response)
        
        return {
            "query": query.query,
            "model": query.model,
            "reasoner": query.reasoner,
            "response": response,
            "evaluation": evaluation
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error running benchmark: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)