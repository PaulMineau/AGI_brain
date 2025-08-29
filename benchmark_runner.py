#!/usr/bin/env python3
"""
Benchmark runner for testing different symbolic reasoners with Ollama models.
"""
import json
import asyncio
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
import ollama
import requests
from pathlib import Path
import subprocess
import sys
import os

class BenchmarkRunner:
    def __init__(self, test_cases_file: str = "benchmarks/test_cases.json", 
                 results_dir: str = "results"):
        self.test_cases_file = test_cases_file
        self.results_dir = Path(results_dir)
        self.results_dir.mkdir(exist_ok=True)
        
        # Load test cases
        with open(test_cases_file, 'r') as f:
            self.test_data = json.load(f)
        
        # Flatten all test cases
        self.all_tests = []
        for category, tests in self.test_data.items():
            for test in tests:
                test['category'] = category
                self.all_tests.append(test)
    
    def get_available_models(self) -> List[str]:
        """Get list of available Ollama models."""
        try:
            models = ollama.list()
            model_names = []
            for model in models.models:  # models.models, not models['models']
                # The model name is in the 'model' attribute
                model_names.append(model.model)
            return model_names
        except Exception as e:
            print(f"Error getting models: {e}")
            return []
    
    def start_mcp_server(self, reasoner_type: str) -> Optional[subprocess.Popen]:
        """Start MCP server for a specific reasoner."""
        try:
            if reasoner_type == "none":
                return None
            
            # Start the MCP server based on reasoner type
            cmd = [sys.executable, f"mcp_server/{reasoner_type}_server.py"]
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, 
                                     stderr=subprocess.PIPE)
            time.sleep(2)  # Give server time to start
            return process
        except Exception as e:
            print(f"Error starting MCP server for {reasoner_type}: {e}")
            return None
    
    def stop_mcp_server(self, process: Optional[subprocess.Popen]):
        """Stop MCP server process."""
        if process:
            process.terminate()
            process.wait()
    
    def call_mcp_reasoner(self, reasoner_type: str, query: str) -> str:
        """Call MCP reasoner with a query."""
        if reasoner_type == "none":
            return ""
        
        try:
            # Make request to MCP HTTP server with shorter timeout
            response = requests.post(
                f"http://localhost:8000/{reasoner_type}/reason",
                json={"query": query},
                timeout=10  # Reduced from 30 to 10 seconds
            )
            if response.status_code == 200:
                result = response.json()
                if result.get("success", False):
                    return result.get("result", "")
                else:
                    return f"Reasoner error: {result.get('error', 'Unknown error')}"
            else:
                return f"HTTP error: {response.status_code}"
        except requests.exceptions.Timeout:
            return f"{reasoner_type} reasoner timeout - using basic reasoning"
        except requests.exceptions.ConnectionError:
            return f"{reasoner_type} reasoner unavailable - proceeding without specialized reasoning"
        except Exception as e:
            print(f"Error calling MCP reasoner {reasoner_type}: {e}")
            return f"Connection error: {str(e)}"
    
    def query_ollama_with_reasoner(self, model: str, question: str, 
                                 reasoner_type: str = "none") -> Dict[str, Any]:
        """Query Ollama model with optional reasoner support."""
        start_time = time.time()
        
        try:
            # Get reasoning from MCP server if applicable
            reasoning_context = ""
            if reasoner_type != "none":
                reasoning_context = self.call_mcp_reasoner(reasoner_type, question)
            
            # Construct prompt with reasoning context
            if reasoning_context:
                prompt = f"""Question: {question}

Reasoning context from {reasoner_type} reasoner:
{reasoning_context}

Please provide your answer based on the question and any relevant reasoning context above."""
            else:
                prompt = f"Question: {question}\n\nPlease provide your answer with clear reasoning."
            
            # Query Ollama
            response = ollama.chat(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": 0.1}  # Low temperature for consistency
            )
            
            end_time = time.time()
            
            return {
                "answer": response['message']['content'],
                "reasoning_context": reasoning_context,
                "response_time": end_time - start_time,
                "model": model,
                "reasoner": reasoner_type,
                "success": True
            }
            
        except Exception as e:
            end_time = time.time()
            return {
                "answer": f"Error: {str(e)}",
                "reasoning_context": "",
                "response_time": end_time - start_time,
                "model": model,
                "reasoner": reasoner_type,
                "success": False,
                "error": str(e)
            }
    
    def evaluate_answer(self, test_case: Dict, response: Dict) -> Dict[str, Any]:
        """Evaluate the quality of an answer."""
        # Simple keyword-based evaluation (can be enhanced)
        answer = response['answer'].lower()
        
        score = 0
        evaluation = {"score": 0, "criteria": {}}
        
        # Check for expected answer if available
        if 'expected_answer' in test_case:
            expected = test_case['expected_answer'].lower()
            if expected in answer:
                score += 30
                evaluation['criteria']['correct_answer'] = True
            else:
                evaluation['criteria']['correct_answer'] = False
        
        # Check for reasoning quality
        if 'expected_reasoning' in test_case:
            expected_reasoning = test_case['expected_reasoning'].lower()
            reasoning_words = expected_reasoning.split()
            matching_words = sum(1 for word in reasoning_words if word in answer)
            reasoning_score = (matching_words / len(reasoning_words)) * 40
            score += reasoning_score
            evaluation['criteria']['reasoning_quality'] = reasoning_score / 40
        
        # Check response length (not too short, not too long)
        length_score = min(20, len(answer.split()) / 2)  # Up to 20 points
        score += length_score
        evaluation['criteria']['response_length'] = length_score / 20
        
        # Check if response shows understanding of the problem
        if any(keyword in answer for keyword in ['because', 'therefore', 'since', 'so', 'thus']):
            score += 10
            evaluation['criteria']['shows_reasoning'] = True
        else:
            evaluation['criteria']['shows_reasoning'] = False
        
        evaluation['score'] = min(100, score)
        return evaluation
    
    def run_benchmark(self, models: List[str], reasoners: List[str], 
                     max_tests: Optional[int] = None) -> Dict[str, Any]:
        """Run complete benchmark across models and reasoners."""
        results = {
            "timestamp": datetime.now().isoformat(),
            "models_tested": models,
            "reasoners_tested": reasoners,
            "results": [],
            "summary": {}
        }
        
        tests_to_run = self.all_tests[:max_tests] if max_tests else self.all_tests
        total_tests = len(tests_to_run) * len(models) * len(reasoners)
        current_test = 0
        
        print(f"Running {total_tests} total tests...")
        
        for model in models:
            for reasoner in reasoners:
                print(f"\nTesting {model} with {reasoner} reasoner...")
                
                # Start MCP server if needed
                mcp_process = self.start_mcp_server(reasoner)
                
                model_reasoner_results = []
                
                try:
                    for test_case in tests_to_run:
                        current_test += 1
                        print(f"Progress: {current_test}/{total_tests} - {test_case['id']}")
                        
                        # Run the test
                        response = self.query_ollama_with_reasoner(
                            model, test_case['question'], reasoner
                        )
                        
                        # Evaluate the response
                        evaluation = self.evaluate_answer(test_case, response)
                        
                        # Store result
                        result = {
                            "test_id": test_case['id'],
                            "test_type": test_case['type'],
                            "category": test_case['category'],
                            "difficulty": test_case['difficulty'],
                            "question": test_case['question'],
                            "model": model,
                            "reasoner": reasoner,
                            "response": response,
                            "evaluation": evaluation,
                            "timestamp": datetime.now().isoformat()
                        }
                        
                        model_reasoner_results.append(result)
                        results["results"].append(result)
                
                finally:
                    # Stop MCP server
                    self.stop_mcp_server(mcp_process)
        
        # Calculate summary statistics
        results["summary"] = self.calculate_summary(results["results"])
        
        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.results_dir / f"benchmark_results_{timestamp}.json"
        
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\nBenchmark complete! Results saved to {results_file}")
        return results
    
    def calculate_summary(self, results: List[Dict]) -> Dict[str, Any]:
        """Calculate summary statistics from benchmark results."""
        summary = {
            "overall": {},
            "by_model": {},
            "by_reasoner": {},
            "by_category": {},
            "by_difficulty": {}
        }
        
        if not results:
            return summary
        
        # Overall statistics
        scores = [r['evaluation']['score'] for r in results]
        response_times = [r['response']['response_time'] for r in results]
        success_rate = sum(1 for r in results if r['response']['success']) / len(results)
        
        summary["overall"] = {
            "total_tests": len(results),
            "average_score": sum(scores) / len(scores),
            "average_response_time": sum(response_times) / len(response_times),
            "success_rate": success_rate,
            "score_distribution": {
                "min": min(scores),
                "max": max(scores),
                "median": sorted(scores)[len(scores)//2]
            }
        }
        
        # By model
        models = set(r['model'] for r in results)
        for model in models:
            model_results = [r for r in results if r['model'] == model]
            model_scores = [r['evaluation']['score'] for r in model_results]
            summary["by_model"][model] = {
                "average_score": sum(model_scores) / len(model_scores),
                "test_count": len(model_results)
            }
        
        # By reasoner
        reasoners = set(r['reasoner'] for r in results)
        for reasoner in reasoners:
            reasoner_results = [r for r in results if r['reasoner'] == reasoner]
            reasoner_scores = [r['evaluation']['score'] for r in reasoner_results]
            summary["by_reasoner"][reasoner] = {
                "average_score": sum(reasoner_scores) / len(reasoner_scores),
                "test_count": len(reasoner_results)
            }
        
        # By category
        categories = set(r['category'] for r in results)
        for category in categories:
            cat_results = [r for r in results if r['category'] == category]
            cat_scores = [r['evaluation']['score'] for r in cat_results]
            summary["by_category"][category] = {
                "average_score": sum(cat_scores) / len(cat_scores),
                "test_count": len(cat_results)
            }
        
        # By difficulty
        difficulties = set(r['difficulty'] for r in results)
        for difficulty in difficulties:
            diff_results = [r for r in results if r['difficulty'] == difficulty]
            diff_scores = [r['evaluation']['score'] for r in diff_results]
            summary["by_difficulty"][difficulty] = {
                "average_score": sum(diff_scores) / len(diff_scores),
                "test_count": len(diff_results)
            }
        
        return summary

def main():
    """Main function to run benchmarks."""
    runner = BenchmarkRunner()
    
    # Get available models
    models = runner.get_available_models()
    print(f"Available models: {models}")
    
    if not models:
        print("No Ollama models found. Please install a model first.")
        return
    
    # Define reasoners to test
    reasoners = ["none", "sympy", "prolog"]  # Add others as they become available
    
    # Run benchmark with first available model for testing
    test_models = models[:1]  # Use first model for quick test
    
    print(f"Running benchmark with models: {test_models}")
    print(f"Testing reasoners: {reasoners}")
    
    results = runner.run_benchmark(test_models, reasoners, max_tests=5)  # Limit for testing
    
    print("\n=== BENCHMARK SUMMARY ===")
    print(f"Overall average score: {results['summary']['overall']['average_score']:.2f}")
    print(f"Success rate: {results['summary']['overall']['success_rate']:.2%}")
    
    print("\nBy Reasoner:")
    for reasoner, stats in results['summary']['by_reasoner'].items():
        print(f"  {reasoner}: {stats['average_score']:.2f}")

if __name__ == "__main__":
    main()