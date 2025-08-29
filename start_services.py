#!/usr/bin/env python3
"""
Startup script to launch all services for the symbolic reasoning benchmark.
"""
import subprocess
import sys
import time
import os
import signal
from pathlib import Path

class ServiceManager:
    def __init__(self):
        self.processes = []
        self.base_dir = Path(__file__).parent
    
    def start_service(self, name: str, command: list, cwd: str = None):
        """Start a service process."""
        print(f"Starting {name}...")
        try:
            if cwd:
                process = subprocess.Popen(command, cwd=cwd)
            else:
                process = subprocess.Popen(command)
            
            self.processes.append((name, process))
            print(f"✅ {name} started (PID: {process.pid})")
            return process
        except Exception as e:
            print(f"❌ Failed to start {name}: {e}")
            return None
    
    def stop_all_services(self):
        """Stop all running services."""
        print("\nStopping all services...")
        for name, process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
                print(f"✅ Stopped {name}")
            except subprocess.TimeoutExpired:
                process.kill()
                print(f"🔥 Force killed {name}")
            except Exception as e:
                print(f"❌ Error stopping {name}: {e}")
    
    def check_ollama(self):
        """Check if Ollama is running."""
        try:
            result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def start_ollama(self):
        """Start Ollama if not running."""
        if self.check_ollama():
            print("✅ Ollama is already running")
            return True
        
        print("Starting Ollama...")
        try:
            # Start Ollama in background
            subprocess.Popen(["ollama", "serve"])
            time.sleep(3)  # Give it time to start
            
            if self.check_ollama():
                print("✅ Ollama started successfully")
                return True
            else:
                print("❌ Failed to start Ollama")
                return False
        except Exception as e:
            print(f"❌ Error starting Ollama: {e}")
            return False
    
    def run_all_services(self):
        """Start all services for the benchmark system."""
        print("🚀 Starting Symbolic Reasoning Benchmark System")
        print("=" * 50)
        
        # 1. Check/Start Ollama
        if not self.start_ollama():
            print("Cannot proceed without Ollama. Please install Ollama and try again.")
            return
        
        time.sleep(2)
        
        # 2. Start MCP HTTP Server
        self.start_service(
            "MCP HTTP Server",
            [sys.executable, "mcp_server/http_server.py"],
            cwd=str(self.base_dir)
        )
        
        time.sleep(3)
        
        # 3. Start FastAPI Server
        self.start_service(
            "FastAPI Server",
            [sys.executable, "api_server.py"],
            cwd=str(self.base_dir)
        )
        
        time.sleep(3)
        
        # 4. Start Gradio UI
        self.start_service(
            "Gradio UI",
            [sys.executable, "gradio_ui.py"],
            cwd=str(self.base_dir)
        )
        
        print("\n🎉 All services started!")
        print("=" * 50)
        print("📊 Gradio UI: http://localhost:7860")
        print("🔧 FastAPI: http://localhost:8001")
        print("🧠 MCP Server: http://localhost:8000")
        print("🤖 Ollama: Running in background")
        print("=" * 50)
        
        try:
            print("\nPress Ctrl+C to stop all services...")
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop_all_services()

def main():
    """Main function."""
    manager = ServiceManager()
    
    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        manager.stop_all_services()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Run all services
    manager.run_all_services()

if __name__ == "__main__":
    main()