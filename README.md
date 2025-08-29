# Symbolic Reasoning Benchmark System

## 🎯 Project Overview

This is a comprehensive intelligence benchmark system that tests local Ollama LLM models with different symbolic reasoning capabilities. The system evaluates how well language models perform on various reasoning tasks with and without specialized symbolic reasoners.

## 🏗️ System Architecture

### Core Components

1. **Benchmark Runner** (`benchmark_runner.py`)
   - Orchestrates benchmark tests across models and reasoners
   - Evaluates responses using multiple criteria
   - Generates comprehensive performance reports

2. **MCP (Model Context Protocol) Servers**
   - `mcp_server/http_server.py` - HTTP wrapper for easy integration
   - `mcp_server/sympy_server.py` - SymPy mathematical reasoning
   - `mcp_server/prolog_server.py` - Prolog logical reasoning

3. **FastAPI Backend** (`api_server.py`)
   - RESTful API for accessing test cases and benchmark results
   - Model and reasoner management endpoints
   - Historical benchmark data

4. **Gradio UI** (`gradio_ui.py`)
   - Interactive web interface for testing and benchmarking
   - Real-time model testing with different reasoners
   - Benchmark visualization and results analysis

5. **Service Orchestration** (`start_services.py`)
   - Unified startup script for all system components
   - Service health monitoring and management

## 📊 Test Categories

The system includes **20 diverse test cases** across 4 categories:

### 1. Reasoning Tests (25% of total)
- **Logical Reasoning**: Evaluates deductive and inductive reasoning
- **Pattern Recognition**: Tests ability to identify and extrapolate patterns
- **Causal Reasoning**: Assesses understanding of cause-and-effect relationships

### 2. Computational Tests
- **Arithmetic**: Basic mathematical calculations
- **Algebra**: Symbolic mathematical manipulation
- **Calculus**: Advanced mathematical operations
- **Geometry**: Spatial reasoning and calculations

### 3. Logic Tests
- **Propositional Logic**: Boolean logic and inference
- **Predicate Logic**: First-order logic representation
- **Set Theory**: Mathematical set operations

### 4. Problem Solving Tests
- **Logical Puzzles**: Multi-step reasoning problems
- **Optimization**: Finding optimal solutions
- **Combinatorics**: Counting and arrangement problems
- **Game Theory**: Strategic decision making

## 🤖 Supported Models

The system works with any Ollama-compatible model. Currently tested with:
- **llama3.2:latest** (2.0 GB) - Fast, lightweight
- **hhao/qwen2.5-coder-tools:latest** (4.7 GB) - Function calling support
- **deepseek-coder-v2:16b** (8.9 GB) - Advanced reasoning
- **deepseek-r1:32b-qwen-distill** (19 GB) - High-performance reasoning

## 🧠 Symbolic Reasoners

### Available Reasoners
1. **None** - Direct LLM responses without additional reasoning
2. **SymPy** - Mathematical expression solving and simplification
3. **Prolog** - Logical inference and rule-based reasoning

### Planned Reasoners
- **Z3 SMT Solver** - Satisfiability modulo theories
- **SageMath** - Advanced mathematical computation
- **Lean/Coq** - Formal theorem proving

## 🚀 Getting Started

### Prerequisites
- **Ollama** installed and running
- **Python 3.9+** with virtual environment
- At least one Ollama model downloaded

### Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Start all services
python start_services.py
```

### Access Points
- **Gradio UI**: http://localhost:7860 - Interactive testing interface
- **FastAPI**: http://localhost:8001 - RESTful API
- **MCP Server**: http://localhost:8000 - Reasoner endpoints

## 📈 Benchmark Results

### Evaluation Metrics
- **Correctness**: Accuracy of answers (0-30 points)
- **Reasoning Quality**: Depth and validity of reasoning (0-40 points)
- **Response Quality**: Clarity and completeness (0-30 points)
- **Total Score**: Combined score out of 100 points

### Sample Results
Recent benchmark with `llama3.2:latest`:
- **Total Tests**: 9 (across 3 reasoners)
- **Average Score**: 61.47/100
- **Success Rate**: 100%
- **Performance by Reasoner**:
  - Prolog: 62.03 points
  - SymPy: 61.31 points
  - None: 61.06 points

## 🎮 Usage Examples

### Interactive Testing
1. Open Gradio UI at http://localhost:7860
2. Navigate to "Interactive Testing" tab
3. Enter your query, select model and reasoner
4. View comprehensive response with reasoning context

### Adding Test Cases
1. Use the "Test Cases" tab in Gradio UI
2. Fill in test details and expected answers
3. Cases are automatically saved to `benchmarks/test_cases.json`

### Running Benchmarks
1. Go to "Run Benchmarks" tab
2. Select models and reasoners to test
3. Set maximum number of tests (or 0 for all)
4. View real-time progress and results

### API Usage
```python
import requests

# Get available models
models = requests.get("http://localhost:8001/models")

# Run a single test
result = requests.post("http://localhost:8001/benchmark/run", 
    json={
        "query": "Solve: 2x + 3 = 7",
        "model": "llama3.2:latest",
        "reasoner": "sympy"
    })
```

## 📁 Project Structure

```
qwen-symbolic-reasoning/
├── benchmark_runner.py      # Core benchmark orchestration
├── api_server.py           # FastAPI backend
├── gradio_ui.py           # Web interface
├── start_services.py      # Service launcher
├── test_system.py         # System validation
├── run_demo.py           # Quick demonstration
├── requirements.txt      # Python dependencies
├── benchmarks/
│   └── test_cases.json   # Test case definitions
├── results/              # Benchmark results storage
├── mcp_server/          # Reasoning server implementations
│   ├── http_server.py   # HTTP wrapper
│   ├── sympy_server.py  # Mathematical reasoning
│   └── prolog_server.py # Logical reasoning
└── symbolic_reasoners/  # Reasoner implementations
    ├── base_reasoner.py
    ├── sympy_reasoner.py
    └── prolog_reasoner.py
```

## 🔬 Key Features

### ✅ Completed Features
- **Multi-model Support**: Test any Ollama model
- **Reasoning Integration**: SymPy and Prolog reasoner support
- **Comprehensive Testing**: 20 diverse test cases across 4 categories
- **Web Interface**: User-friendly Gradio UI
- **API Access**: RESTful API for programmatic access
- **Result Visualization**: Charts and performance analytics
- **Test Case Management**: Add/edit test cases through UI
- **Service Orchestration**: One-command startup
- **Benchmark Persistence**: Results saved with timestamps

### 🚀 Advanced Capabilities
- **Reasoner Discovery**: Search and enable new reasoners
- **Performance Analytics**: Detailed scoring and evaluation
- **Historical Tracking**: Compare performance over time
- **Flexible Testing**: Custom queries and test parameters
- **Error Handling**: Robust error management and recovery

## 📊 Performance Insights

The benchmark reveals interesting patterns:
- **Model Size vs. Performance**: Larger models don't always perform better
- **Reasoner Impact**: Specialized reasoners show marginal improvement on specific tasks
- **Task Difficulty**: Logical reasoning tasks are most challenging
- **Response Time**: Trade-offs between accuracy and speed

## 🛠️ Development & Extension

### Adding New Reasoners
1. Implement reasoner in `symbolic_reasoners/`
2. Create MCP server in `mcp_server/`
3. Add HTTP endpoint to `mcp_server/http_server.py`
4. Update reasoner list in configuration

### Adding Test Cases
- Use Gradio UI for interactive addition
- Direct JSON editing in `benchmarks/test_cases.json`
- API endpoint for programmatic addition

### Customizing Evaluation
- Modify `evaluate_answer()` in `benchmark_runner.py`
- Add new scoring criteria and weights
- Implement domain-specific evaluation metrics

## 🎯 Future Enhancements

1. **Advanced Reasoners**: Z3, SageMath, theorem provers
2. **Multi-modal Testing**: Image and code reasoning tasks
3. **Comparative Analysis**: Model-to-model performance comparison
4. **Real-time Monitoring**: Live performance dashboards
5. **Cloud Integration**: Distributed benchmarking capabilities

This system provides a comprehensive framework for evaluating and improving symbolic reasoning capabilities in language models, offering both researchers and practitioners powerful tools for assessment and development.