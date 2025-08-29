#!/usr/bin/env python3
"""
Run a quick demonstration benchmark.
"""
import time
import json
from benchmark_runner import BenchmarkRunner

def main():
    print("🚀 Running Demonstration Benchmark")
    print("=" * 50)
    
    # Initialize runner
    runner = BenchmarkRunner()
    
    # Get available models
    models = runner.get_available_models()
    print(f"Available models: {models}")
    
    if not models:
        print("No models available!")
        return
    
    # Use the smallest/fastest model
    preferred_models = ["llama3.2:latest", "hhao/qwen2.5-coder-tools:latest"]
    test_model = None
    
    for preferred in preferred_models:
        if preferred in models:
            test_model = preferred
            break
    
    if not test_model:
        test_model = models[0]  # Fallback to first available
    
    print(f"Using model: {test_model}")
    
    # Test reasoners
    reasoners = ["none", "sympy", "prolog"]
    
    # Run a small benchmark
    print("\n🧪 Running quick tests...")
    results = runner.run_benchmark([test_model], reasoners, max_tests=3)
    
    print("\n📊 Results Summary:")
    print(f"Total tests: {results['summary']['overall']['total_tests']}")
    print(f"Average score: {results['summary']['overall']['average_score']:.2f}")
    print(f"Success rate: {results['summary']['overall']['success_rate']:.2%}")
    
    print("\n🧠 Performance by Reasoner:")
    for reasoner, stats in results['summary']['by_reasoner'].items():
        print(f"  {reasoner}: {stats['average_score']:.2f} points")
    
    print("\n✅ Demonstration completed!")
    print(f"Full results saved in: results/")

if __name__ == "__main__":
    main()