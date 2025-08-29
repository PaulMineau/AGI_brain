#!/usr/bin/env python3
"""
Quick test script to verify the benchmark system works.
"""
import sys
import time
import subprocess
import requests
import json
from pathlib import Path

def test_mcp_server():
    """Test the MCP HTTP server."""
    print("Testing MCP Server...")
    
    # Start MCP server
    mcp_process = subprocess.Popen([
        sys.executable, "mcp_server/http_server.py"
    ])
    
    time.sleep(3)  # Wait for server to start
    
    try:
        # Test health check
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ MCP Server is running")
            
            # Test SymPy reasoner
            test_response = requests.post(
                "http://localhost:8000/sympy/reason",
                json={"query": "2*x + 3 = 7"},
                timeout=10
            )
            
            if test_response.status_code == 200:
                result = test_response.json()
                print(f"✅ SymPy test result: {result}")
            else:
                print(f"❌ SymPy test failed: {test_response.status_code}")
        else:
            print(f"❌ MCP Server health check failed: {response.status_code}")
    
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to MCP Server: {e}")
    
    finally:
        mcp_process.terminate()

def test_ollama():
    """Test Ollama connection."""
    print("Testing Ollama...")
    
    try:
        import ollama
        models = ollama.list()
        print(f"✅ Ollama is running with {len(models['models'])} models")
        for model in models['models']:
            print(f"  - {model['name']}")
        return True
    except Exception as e:
        print(f"❌ Ollama test failed: {e}")
        return False

def run_mini_benchmark():
    """Run a mini benchmark with existing models."""
    print("Running mini benchmark...")
    
    if not test_ollama():
        print("Cannot run benchmark without Ollama")
        return
    
    # Start MCP server
    mcp_process = subprocess.Popen([
        sys.executable, "mcp_server/http_server.py"
    ])
    
    time.sleep(3)
    
    try:
        from benchmark_runner import BenchmarkRunner
        
        runner = BenchmarkRunner()
        models = runner.get_available_models()
        
        if not models:
            print("No models available for testing")
            return
        
        print(f"Testing with model: {models[0]}")
        
        # Run a simple test
        result = runner.query_ollama_with_reasoner(
            models[0], 
            "What is 2 + 2?", 
            "none"
        )
        
        print("✅ Mini benchmark completed!")
        print(f"Model: {result['model']}")
        print(f"Answer: {result['answer'][:100]}...")
        print(f"Response time: {result['response_time']:.2f}s")
    
    except Exception as e:
        print(f"❌ Mini benchmark failed: {e}")
    
    finally:
        mcp_process.terminate()

def main():
    """Main test function."""
    print("🧪 Testing Symbolic Reasoning Benchmark System")
    print("=" * 50)
    
    # Change to the correct directory
    script_dir = Path(__file__).parent
    import os
    os.chdir(script_dir)
    
    # Run tests
    test_mcp_server()
    print()
    
    run_mini_benchmark()
    print()
    
    print("🎉 Testing completed!")
    print("\nTo start the full system, run:")
    print("  python start_services.py")

if __name__ == "__main__":
    main()