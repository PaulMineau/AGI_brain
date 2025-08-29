#!/usr/bin/env python3
"""
Comprehensive benchmark script with better progress tracking and error handling.
"""
from benchmark_runner import BenchmarkRunner
import json
import time
from datetime import datetime

def run_comprehensive_benchmark():
    """Run comprehensive benchmark with all models and reasoners."""
    print("🚀 Starting Comprehensive Benchmark")
    print("=" * 60)
    
    # Initialize
    runner = BenchmarkRunner()
    models = runner.get_available_models()
    reasoners = ['none', 'sympy', 'prolog']
    
    print(f"📊 Benchmark Configuration:")
    print(f"  Models: {len(models)}")
    for i, model in enumerate(models, 1):
        print(f"    {i}. {model}")
    print(f"  Reasoners: {reasoners}")
    print(f"  Test cases: {len(runner.all_tests)}")
    print(f"  Total combinations: {len(models) * len(reasoners) * len(runner.all_tests)}")
    
    print(f"\n⏱️  Estimated time: ~{len(models) * len(reasoners) * len(runner.all_tests) * 0.5:.0f} minutes")
    
    # Run benchmark
    start_time = time.time()
    print(f"\n🧪 Starting benchmark at {datetime.now().strftime('%H:%M:%S')}")
    
    try:
        results = runner.run_benchmark(models, reasoners)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print(f"\n✅ Benchmark completed in {duration/60:.1f} minutes")
        print("=" * 60)
        
        # Display comprehensive results
        display_results(results)
        
        return results
        
    except KeyboardInterrupt:
        print(f"\n⚠️  Benchmark interrupted by user")
        return None
    except Exception as e:
        print(f"\n❌ Benchmark failed: {e}")
        return None

def display_results(results):
    """Display comprehensive benchmark results."""
    summary = results['summary']
    
    print("📈 COMPREHENSIVE BENCHMARK RESULTS")
    print("=" * 60)
    
    # Overall statistics
    overall = summary['overall']
    print(f"🎯 Overall Performance:")
    print(f"  Total tests: {overall['total_tests']}")
    print(f"  Average score: {overall['average_score']:.2f}/100")
    print(f"  Success rate: {overall['success_rate']:.2%}")
    print(f"  Average response time: {overall['average_response_time']:.2f}s")
    print(f"  Score range: {overall['score_distribution']['min']:.1f} - {overall['score_distribution']['max']:.1f}")
    
    # Performance by model
    print(f"\n🤖 Performance by Model:")
    model_scores = [(model, stats['average_score']) for model, stats in summary['by_model'].items()]
    model_scores.sort(key=lambda x: x[1], reverse=True)
    
    for i, (model, score) in enumerate(model_scores, 1):
        print(f"  {i}. {model[:50]:<50} {score:6.2f} points")
    
    # Performance by reasoner
    print(f"\n🧠 Performance by Reasoner:")
    reasoner_scores = [(reasoner, stats['average_score']) for reasoner, stats in summary['by_reasoner'].items()]
    reasoner_scores.sort(key=lambda x: x[1], reverse=True)
    
    for i, (reasoner, score) in enumerate(reasoner_scores, 1):
        print(f"  {i}. {reasoner:<20} {score:6.2f} points")
    
    # Performance by category
    print(f"\n📚 Performance by Category:")
    category_scores = [(category, stats['average_score']) for category, stats in summary['by_category'].items()]
    category_scores.sort(key=lambda x: x[1], reverse=True)
    
    for i, (category, score) in enumerate(category_scores, 1):
        print(f"  {i}. {category:<25} {score:6.2f} points")
    
    # Performance by difficulty
    print(f"\n⚡ Performance by Difficulty:")
    difficulty_scores = [(difficulty, stats['average_score']) for difficulty, stats in summary['by_difficulty'].items()]
    difficulty_order = {'easy': 1, 'medium': 2, 'hard': 3}
    difficulty_scores.sort(key=lambda x: difficulty_order.get(x[0], 4))
    
    for difficulty, score in difficulty_scores:
        print(f"  {difficulty:<10} {score:6.2f} points")
    
    # Best combinations
    print(f"\n🏆 Top Model-Reasoner Combinations:")
    combinations = []
    for result in results['results']:
        key = f"{result['model']} + {result['reasoner']}"
        score = result['evaluation']['score']
        combinations.append((key, score))
    
    # Group by combination and calculate average
    combo_scores = {}
    for combo, score in combinations:
        if combo not in combo_scores:
            combo_scores[combo] = []
        combo_scores[combo].append(score)
    
    combo_averages = [(combo, sum(scores)/len(scores)) for combo, scores in combo_scores.items()]
    combo_averages.sort(key=lambda x: x[1], reverse=True)
    
    for i, (combo, score) in enumerate(combo_averages[:5], 1):
        print(f"  {i}. {combo:<60} {score:6.2f} points")

def main():
    """Main function."""
    results = run_comprehensive_benchmark()
    
    if results:
        # Find the results file
        import glob
        results_files = glob.glob("results/benchmark_results_*.json")
        if results_files:
            latest_file = max(results_files)
            print(f"\n📁 Detailed results saved to: {latest_file}")
        
        print(f"\n🎉 Benchmark complete! Check the results folder for detailed data.")

if __name__ == "__main__":
    main()