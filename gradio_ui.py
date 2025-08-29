#!/usr/bin/env python3
"""
Gradio UI for testing symbolic reasoners and viewing benchmark results.
"""
import gradio as gr
import json
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from typing import List, Dict, Any
import ollama
from benchmark_runner import BenchmarkRunner
import asyncio
import threading
import glob
from pathlib import Path

# Global state
current_test_cases = {}
benchmark_runner = None

def load_test_cases():
    """Load test cases from file."""
    global current_test_cases
    try:
        with open("benchmarks/test_cases.json", "r") as f:
            current_test_cases = json.load(f)
    except FileNotFoundError:
        current_test_cases = {}
    return current_test_cases

def save_test_cases():
    """Save test cases to file."""
    with open("benchmarks/test_cases.json", "w") as f:
        json.dump(current_test_cases, f, indent=2)

def get_available_models():
    """Get available Ollama models."""
    try:
        models = ollama.list()
        return [model.model for model in models.models]
    except:
        return ["No models available"]

def get_reasoners():
    """Get available reasoners."""
    try:
        with open("reasoners_config.json", "r") as f:
            config = json.load(f)
        return [r["name"] for r in config if r.get("enabled", True)]
    except:
        return ["none", "sympy", "prolog"]

def search_reasoners_api(query: str):
    """Search for reasoners using the API."""
    try:
        response = requests.post(
            "http://localhost:8001/reasoners/search",
            params={"query": query},
            timeout=10
        )
        if response.status_code == 200:
            reasoners = response.json()["reasoners"]
            return [f"{r['name']} - {r['description']}" for r in reasoners]
        else:
            return ["API not available"]
    except:
        return ["API not available - using local reasoners"]

def test_single_query(query: str, model: str, reasoner: str):
    """Test a single query with specified model and reasoner."""
    try:
        global benchmark_runner
        if benchmark_runner is None:
            benchmark_runner = BenchmarkRunner()
        
        result = benchmark_runner.query_ollama_with_reasoner(model, query, reasoner)
        
        # Format the response
        response_text = f"**Model:** {model}\n"
        response_text += f"**Reasoner:** {reasoner}\n"
        response_text += f"**Response Time:** {result['response_time']:.2f}s\n\n"
        
        if result.get('reasoning_context'):
            response_text += f"**Reasoning Context:**\n{result['reasoning_context']}\n\n"
        
        response_text += f"**Answer:**\n{result['answer']}"
        
        return response_text
    
    except Exception as e:
        return f"Error: {str(e)}"

def add_test_case(test_id: str, category: str, test_type: str, question: str, 
                 expected_answer: str, expected_reasoning: str, difficulty: str):
    """Add a new test case."""
    global current_test_cases
    
    if not test_id or not question:
        return "Error: Test ID and Question are required", current_test_cases
    
    if category not in current_test_cases:
        current_test_cases[category] = []
    
    # Check for duplicate ID
    existing_ids = {tc["id"] for tc in current_test_cases[category]}
    if test_id in existing_ids:
        return f"Error: Test ID '{test_id}' already exists in category '{category}'", current_test_cases
    
    new_test = {
        "id": test_id,
        "type": test_type,
        "question": question,
        "difficulty": difficulty
    }
    
    if expected_answer:
        new_test["expected_answer"] = expected_answer
    if expected_reasoning:
        new_test["expected_reasoning"] = expected_reasoning
    
    current_test_cases[category].append(new_test)
    save_test_cases()
    
    return f"Test case '{test_id}' added successfully to '{category}'", current_test_cases

def run_full_benchmark(selected_models: List[str], selected_reasoners: List[str], max_tests: int):
    """Run full benchmark with selected models and reasoners."""
    global benchmark_runner
    
    if not selected_models or not selected_reasoners:
        return "Please select at least one model and one reasoner"
    
    try:
        if benchmark_runner is None:
            benchmark_runner = BenchmarkRunner()
        
        # Run benchmark in a separate thread to avoid blocking UI
        def run_benchmark():
            return benchmark_runner.run_benchmark(
                selected_models, selected_reasoners, max_tests if max_tests > 0 else None
            )
        
        # For now, run synchronously (in production, use async)
        results = run_benchmark()
        
        summary = results["summary"]["overall"]
        return f"""
Benchmark completed successfully!

**Results Summary:**
- Total tests: {summary['total_tests']}
- Average score: {summary['average_score']:.2f}
- Success rate: {summary['success_rate']:.2%}
- Average response time: {summary['average_response_time']:.2f}s

Results saved to results folder.
"""
    
    except Exception as e:
        return f"Error running benchmark: {str(e)}"

def format_benchmark_summary(summary: Dict):
    """Format benchmark summary for display."""
    if not summary:
        return "No benchmark data available"
    
    text = "# Benchmark Results Summary\n\n"
    
    if "overall" in summary:
        overall = summary["overall"]
        text += f"## Overall Statistics\n"
        text += f"- **Total Tests:** {overall.get('total_tests', 0)}\n"
        text += f"- **Average Score:** {overall.get('average_score', 0):.2f}\n"
        text += f"- **Success Rate:** {overall.get('success_rate', 0):.2%}\n"
        text += f"- **Average Response Time:** {overall.get('average_response_time', 0):.2f}s\n\n"
    
    if "by_reasoner" in summary:
        text += "## Performance by Reasoner\n"
        for reasoner, stats in summary["by_reasoner"].items():
            text += f"- **{reasoner}:** {stats.get('average_score', 0):.2f} ({stats.get('test_count', 0)} tests)\n"
        text += "\n"
    
    if "by_category" in summary:
        text += "## Performance by Category\n"
        for category, stats in summary["by_category"].items():
            text += f"- **{category}:** {stats.get('average_score', 0):.2f} ({stats.get('test_count', 0)} tests)\n"
        text += "\n"
    
    return text

def load_benchmark_data():
    """Load benchmark data from latest results file."""
    try:
        import glob
        results_files = glob.glob("results/benchmark_results_*.json")
        if not results_files:
            return None
        
        latest_file = max(results_files)
        with open(latest_file, "r") as f:
            data = json.load(f)
        
        return data
    except:
        return None

def create_overview_chart():
    """Create overview benchmark visualization."""
    try:
        data = load_benchmark_data()
        if not data or not data.get("results"):
            # Return empty figure if no data
            fig = px.scatter(title="No benchmark data available")
            fig.update_layout(
                xaxis={'visible': False},
                yaxis={'visible': False},
                annotations=[{
                    'text': 'No benchmark results found. Run a benchmark first.',
                    'xref': 'paper',
                    'yref': 'paper',
                    'x': 0.5,
                    'y': 0.5,
                    'xanchor': 'center',
                    'yanchor': 'middle',
                    'showarrow': False,
                    'font': {'size': 16}
                }]
            )
            return fig
        
        results = data["results"]
        
        # Create DataFrame
        df = pd.DataFrame([{
            "Model": r["model"].split("/")[-1][:20],  # Shorten model names
            "Reasoner": r["reasoner"],
            "Score": r["evaluation"]["score"],
            "Category": r["category"],
            "Difficulty": r["difficulty"],
            "Test_Type": r["test_type"],
            "Response_Time": r["response"]["response_time"]
        } for r in results])
        
        # Create comparison chart
        fig = px.box(df, x="Reasoner", y="Score", color="Model",
                    title="Score Distribution by Reasoner and Model")
        fig.update_layout(height=500)
        
        return fig
    except Exception as e:
        return create_empty_chart(f"Error: {str(e)}")
        
def create_model_performance_chart():
    """Create model + reasoner performance ranking chart."""
    try:
        data = load_benchmark_data()
        if not data or not data.get("results"):
            return create_empty_chart("No benchmark data available")
        
        results = data["results"]
        
        # Create DataFrame
        df = pd.DataFrame([{
            "Model": r["model"].split("/")[-1][:15],
            "Reasoner": r["reasoner"],
            "Score": r["evaluation"]["score"],
            "Combination": f"{r['model'].split('/')[-1][:10]} + {r['reasoner']}"
        } for r in results])
        
        # Calculate average scores by combination
        avg_scores = df.groupby("Combination")["Score"].mean().reset_index()
        avg_scores = avg_scores.sort_values("Score", ascending=True)
        
        fig = px.bar(avg_scores, x="Score", y="Combination", orientation="h",
                    title="Average Performance by Model + Reasoner Combination")
        fig.update_layout(height=400, margin=dict(l=150))
        
        return fig
    except Exception as e:
        return create_empty_chart(f"Error: {str(e)}")

def create_category_charts():
    """Create charts for each test category."""
    try:
        data = load_benchmark_data()
        if not data or not data.get("results"):
            empty = create_empty_chart("No data")
            return empty, empty, empty, empty
        
        results = data["results"]
        df = pd.DataFrame([{
            "Model": r["model"].split("/")[-1][:10],
            "Reasoner": r["reasoner"],
            "Score": r["evaluation"]["score"],
            "Category": r["category"]
        } for r in results])
        
        categories = df["Category"].unique()
        charts = []
        
        for i, category in enumerate(categories[:4]):  # Limit to 4 categories
            cat_data = df[df["Category"] == category]
            if not cat_data.empty:
                fig = px.box(cat_data, x="Reasoner", y="Score", color="Model",
                           title=f"{category} Performance")
                fig.update_layout(height=300)
                charts.append(fig)
            else:
                charts.append(create_empty_chart(f"No data for {category}"))
        
        # Pad with empty charts if needed
        while len(charts) < 4:
            charts.append(create_empty_chart("No data"))
            
        return charts[0], charts[1], charts[2], charts[3]
    except Exception as e:
        empty = create_empty_chart(f"Error: {str(e)}")
        return empty, empty, empty, empty

def create_difficulty_analysis():
    """Create difficulty analysis chart."""
    try:
        data = load_benchmark_data()
        if not data or not data.get("results"):
            return create_empty_chart("No benchmark data available")
        
        results = data["results"]
        df = pd.DataFrame([{
            "Difficulty": r["difficulty"],
            "Score": r["evaluation"]["score"],
            "Reasoner": r["reasoner"]
        } for r in results])
        
        fig = px.violin(df, x="Difficulty", y="Score", color="Reasoner",
                       title="Score Distribution by Difficulty Level")
        fig.update_layout(height=400)
        
        return fig
    except Exception as e:
        return create_empty_chart(f"Error: {str(e)}")

def create_empty_chart(message):
    """Create an empty chart with a message."""
    fig = px.scatter(title=message)
    fig.update_layout(
        xaxis={'visible': False},
        yaxis={'visible': False},
        annotations=[{
            'text': message,
            'xref': 'paper',
            'yref': 'paper',
            'x': 0.5,
            'y': 0.5,
            'xanchor': 'center',
            'yanchor': 'middle',
            'showarrow': False,
            'font': {'size': 14}
        }]
    )
    return fig

def create_category_charts():
    """Create charts for each test category."""
    data = load_benchmark_data()
    if not data or not data.get("results"):
        return None, None, None, None
    
    results = data["results"]
    df = pd.DataFrame([{
        "Model": r["model"].split("/")[-1][:20],
        "Reasoner": r["reasoner"],
        "Score": r["evaluation"]["score"],
        "Category": r["category"],
        "Difficulty": r["difficulty"],
        "Test_Type": r["test_type"]
    } for r in results])
    
    # Chart for each category
    categories = df["Category"].unique()
    charts = []
    
    for category in categories:
        cat_df = df[df["Category"] == category]
        
        # Calculate average scores by model-reasoner combination
        avg_scores = cat_df.groupby(["Model", "Reasoner"])["Score"].mean().reset_index()
        avg_scores["Combination"] = avg_scores["Model"] + " + " + avg_scores["Reasoner"]
        
        fig = px.bar(avg_scores, x="Combination", y="Score", color="Reasoner",
                    title=f"{category.replace('_', ' ').title()} - Average Scores",
                    labels={"Score": "Average Score", "Combination": "Model + Reasoner"})
        fig.update_xaxes(tickangle=45)
        fig.update_layout(height=400, margin=dict(b=120))
        charts.append(fig)
    
    # Pad with None if we have fewer than 4 categories
    while len(charts) < 4:
        charts.append(None)
    
    return charts[0], charts[1], charts[2], charts[3]

def create_model_performance_chart():
    """Create model performance comparison chart."""
    data = load_benchmark_data()
    if not data or not data.get("results"):
        return None
    
    results = data["results"]
    df = pd.DataFrame([{
        "Model": r["model"].split("/")[-1][:25],
        "Reasoner": r["reasoner"],
        "Score": r["evaluation"]["score"],
        "Response_Time": r["response"]["response_time"]
    } for r in results])
    
    # Calculate average scores by model-reasoner combination
    avg_data = df.groupby(["Model", "Reasoner"]).agg({
        "Score": "mean",
        "Response_Time": "mean"
    }).reset_index()
    
    avg_data["Combination"] = avg_data["Model"] + " + " + avg_data["Reasoner"]
    avg_data = avg_data.sort_values("Score", ascending=True)
    
    fig = px.bar(avg_data, x="Score", y="Combination", color="Reasoner",
                orientation="h",
                title="Model + Reasoner Performance Ranking",
                labels={"Score": "Average Score", "Combination": "Model + Reasoner"},
                text="Score")
    
    fig.update_traces(texttemplate='%{text:.1f}', textposition='outside')
    fig.update_layout(height=600, margin=dict(l=200))
    
    return fig

def create_difficulty_analysis():
    """Create difficulty analysis chart."""
    data = load_benchmark_data()
    if not data or not data.get("results"):
        return None
    
    results = data["results"]
    df = pd.DataFrame([{
        "Model": r["model"].split("/")[-1][:20],
        "Reasoner": r["reasoner"],
        "Score": r["evaluation"]["score"],
        "Difficulty": r["difficulty"]
    } for r in results])
    
    # Average by difficulty and reasoner
    avg_by_diff = df.groupby(["Difficulty", "Reasoner"])["Score"].mean().reset_index()
    
    fig = px.bar(avg_by_diff, x="Difficulty", y="Score", color="Reasoner",
                title="Performance by Test Difficulty",
                barmode="group")
    fig.update_layout(height=400)
    
    return fig

def get_benchmark_summary():
    """Get formatted benchmark summary."""
    data = load_benchmark_data()
    if not data:
        return "No benchmark results found."
    
    summary = data.get("summary", {}).get("overall", {})
    if not summary:
        return "No summary data available."
    
    text = f"""# 📊 Benchmark Results Summary

## Overall Statistics
- **Total Tests**: {summary.get('total_tests', 0)}
- **Average Score**: {summary.get('average_score', 0):.2f}/100
- **Success Rate**: {summary.get('success_rate', 0):.2%}
- **Average Response Time**: {summary.get('average_response_time', 0):.2f}s

## Top Performers
"""
    
    # Add model rankings
    model_stats = data.get("summary", {}).get("by_model", {})
    if model_stats:
        text += "\n### 🤖 By Model:\n"
        sorted_models = sorted(model_stats.items(), key=lambda x: x[1]['average_score'], reverse=True)
        for i, (model, stats) in enumerate(sorted_models[:5], 1):
            short_name = model.split("/")[-1][:30]
            text += f"{i}. **{short_name}**: {stats['average_score']:.2f} points\n"
    
    # Add reasoner rankings
    reasoner_stats = data.get("summary", {}).get("by_reasoner", {})
    if reasoner_stats:
        text += "\n### 🧠 By Reasoner:\n"
        sorted_reasoners = sorted(reasoner_stats.items(), key=lambda x: x[1]['average_score'], reverse=True)
        for i, (reasoner, stats) in enumerate(sorted_reasoners, 1):
            text += f"{i}. **{reasoner}**: {stats['average_score']:.2f} points\n"
    
    # Add category performance
    category_stats = data.get("summary", {}).get("by_category", {})
    if category_stats:
        text += "\n### 📚 By Category:\n"
        sorted_categories = sorted(category_stats.items(), key=lambda x: x[1]['average_score'], reverse=True)
        for i, (category, stats) in enumerate(sorted_categories, 1):
            cat_name = category.replace('_', ' ').title()
            text += f"{i}. **{cat_name}**: {stats['average_score']:.2f} points\n"
    
    return text

# Initialize data
load_test_cases()

# Create Gradio interface
with gr.Blocks(title="Symbolic Reasoning Benchmark", theme=gr.themes.Soft()) as app:
    gr.Markdown("# 🧠 Symbolic Reasoning Benchmark")
    gr.Markdown("Test and benchmark different symbolic reasoners with Ollama models")
    
    with gr.Tabs():
        # Tab 1: Interactive Testing
        with gr.Tab("🧪 Interactive Testing"):
            gr.Markdown("## Test Queries with Different Models and Reasoners")
            
            with gr.Row():
                with gr.Column():
                    query_input = gr.Textbox(
                        label="Query",
                        placeholder="Enter your question or problem...",
                        lines=3
                    )
                    model_dropdown = gr.Dropdown(
                        choices=get_available_models(),
                        label="Select Model",
                        value=get_available_models()[0] if get_available_models() else None
                    )
                    reasoner_dropdown = gr.Dropdown(
                        choices=get_reasoners(),
                        label="Select Reasoner",
                        value="none"
                    )
                    test_btn = gr.Button("Test Query", variant="primary")
                
                with gr.Column():
                    response_output = gr.Markdown(label="Response")
            
            test_btn.click(
                test_single_query,
                inputs=[query_input, model_dropdown, reasoner_dropdown],
                outputs=response_output
            )
        
        # Tab 2: Model Selection
        with gr.Tab("🤖 Model Selection"):
            gr.Markdown("## Available Ollama Models")
            
            models_list = gr.Dataframe(
                value=[[model] for model in get_available_models()],
                headers=["Model Name"],
                interactive=False
            )
            
            refresh_models_btn = gr.Button("Refresh Models")
            refresh_models_btn.click(
                lambda: [[model] for model in get_available_models()],
                outputs=models_list
            )
        
        # Tab 3: Reasoner Discovery
        with gr.Tab("🔍 Reasoner Discovery"):
            gr.Markdown("## Find and Enable Reasoners")
            
            with gr.Row():
                search_query = gr.Textbox(
                    label="Search Query",
                    placeholder="e.g., 'best symbolic reasoners'",
                    value="best symbolic reasoners"
                )
                search_btn = gr.Button("Search")
            
            reasoners_checklist = gr.CheckboxGroup(
                label="Available Reasoners",
                choices=[],
                value=[]
            )
            
            save_reasoners_btn = gr.Button("Save Selected Reasoners")
            reasoner_status = gr.Textbox(label="Status", interactive=False)
            
            def search_and_update(query):
                reasoners = search_reasoners_api(query)
                return gr.CheckboxGroup(choices=reasoners, value=[])
            
            search_btn.click(
                search_and_update,
                inputs=search_query,
                outputs=reasoners_checklist
            )
            
            def save_selected_reasoners(selected):
                # Save selected reasoners (simplified)
                return f"Selected reasoners: {', '.join(selected)}"
            
            save_reasoners_btn.click(
                save_selected_reasoners,
                inputs=reasoners_checklist,
                outputs=reasoner_status
            )
        
        # Tab 4: Test Case Management
        with gr.Tab("📝 Test Cases"):
            gr.Markdown("## Manage Test Cases")
            
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Add New Test Case")
                    test_id = gr.Textbox(label="Test ID")
                    test_category = gr.Dropdown(
                        choices=["reasoning_tests", "computational_tests", "logic_tests", "problem_solving_tests"],
                        label="Category",
                        value="reasoning_tests"
                    )
                    test_type = gr.Textbox(label="Test Type", value="logical_reasoning")
                    test_question = gr.Textbox(label="Question", lines=3)
                    test_expected_answer = gr.Textbox(label="Expected Answer (optional)")
                    test_expected_reasoning = gr.Textbox(label="Expected Reasoning (optional)", lines=2)
                    test_difficulty = gr.Dropdown(
                        choices=["easy", "medium", "hard"],
                        label="Difficulty",
                        value="medium"
                    )
                    add_test_btn = gr.Button("Add Test Case", variant="primary")
                
                with gr.Column():
                    gr.Markdown("### Current Test Cases")
                    test_cases_display = gr.JSON(value=current_test_cases, label="Test Cases")
                    add_status = gr.Textbox(label="Status", interactive=False)
            
            add_test_btn.click(
                add_test_case,
                inputs=[test_id, test_category, test_type, test_question, 
                       test_expected_answer, test_expected_reasoning, test_difficulty],
                outputs=[add_status, test_cases_display]
            )
        
        # Tab 5: Run Benchmarks
        with gr.Tab("🏃 Run Benchmarks"):
            gr.Markdown("## Execute Full Benchmark Suite")
            
            with gr.Row():
                with gr.Column():
                    benchmark_models = gr.CheckboxGroup(
                        choices=get_available_models(),
                        label="Select Models to Test",
                        value=get_available_models()[:1] if get_available_models() else []
                    )
                    benchmark_reasoners = gr.CheckboxGroup(
                        choices=get_reasoners(),
                        label="Select Reasoners to Test",
                        value=get_reasoners()
                    )
                    max_tests_input = gr.Number(
                        label="Max Tests (0 for all)",
                        value=5,
                        minimum=0
                    )
                    run_benchmark_btn = gr.Button("Run Benchmark", variant="primary")
                
                with gr.Column():
                    benchmark_output = gr.Textbox(
                        label="Benchmark Results",
                        lines=10,
                        interactive=False
                    )
            
            run_benchmark_btn.click(
                run_full_benchmark,
                inputs=[benchmark_models, benchmark_reasoners, max_tests_input],
                outputs=benchmark_output
            )
        
        # Tab 6: View Results
        with gr.Tab("📊 Benchmark Results"):
            gr.Markdown("## Comprehensive Benchmark Results Analysis")
            
            with gr.Row():
                refresh_results_btn = gr.Button("🔄 Refresh Results", variant="primary")
            
            # Summary section
            results_summary = gr.Markdown(value=get_benchmark_summary())
            
            # Overview chart
            with gr.Row():
                overview_chart = gr.Plot(label="Overview - Score Distribution", value=create_overview_chart())
            
            # Model performance ranking
            with gr.Row():
                model_performance_chart = gr.Plot(label="Model + Reasoner Performance Ranking", 
                                                 value=create_model_performance_chart())
            
            # Category-specific charts
            gr.Markdown("### 📚 Performance by Test Category")
            cat1, cat2, cat3, cat4 = create_category_charts()
            with gr.Row():
                with gr.Column():
                    category_chart_1 = gr.Plot(label="Category 1", value=cat1)
                with gr.Column():
                    category_chart_2 = gr.Plot(label="Category 2", value=cat2)
            
            with gr.Row():
                with gr.Column():
                    category_chart_3 = gr.Plot(label="Category 3", value=cat3)
                with gr.Column():
                    category_chart_4 = gr.Plot(label="Category 4", value=cat4)
            
            # Difficulty analysis
            with gr.Row():
                difficulty_chart = gr.Plot(label="Performance by Difficulty", value=create_difficulty_analysis())
            
            def refresh_all_charts():
                """Refresh all benchmark charts and summary."""
                summary = get_benchmark_summary()
                overview = create_overview_chart()
                model_perf = create_model_performance_chart()
                cat1, cat2, cat3, cat4 = create_category_charts()
                difficulty = create_difficulty_analysis()
                
                return summary, overview, model_perf, cat1, cat2, cat3, cat4, difficulty
            
            refresh_results_btn.click(
                refresh_all_charts,
                outputs=[results_summary, overview_chart, model_performance_chart, 
                        category_chart_1, category_chart_2, category_chart_3, 
                        category_chart_4, difficulty_chart]
            )
            
            # Load initial data
            initial_summary = get_benchmark_summary()
            results_summary.value = initial_summary

# Launch the app
if __name__ == "__main__":
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        debug=True
    )