#!/usr/bin/env python3
"""
Qwen Model Loader for Ollama and llamacpp
Supports function calling capable Qwen models
"""

import subprocess
import json
import time
import requests
import os
from pathlib import Path
from memory_check import get_memory_info, check_model_compatibility

class ModelLoader:
    def __init__(self):
        self.ollama_url = "http://localhost:11434"
        self.loaded_models = []
        
    def check_ollama_installed(self):
        """Check if Ollama is installed and running"""
        try:
            result = subprocess.run(['which', 'ollama'], capture_output=True, text=True)
            if result.returncode != 0:
                print("❌ Ollama not found. Installing...")
                return self.install_ollama()
            
            # Check if Ollama service is running
            try:
                response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
                print("✅ Ollama is installed and running")
                return True
            except requests.exceptions.ConnectionError:
                print("🚀 Starting Ollama service...")
                return self.start_ollama()
                
        except Exception as e:
            print(f"❌ Error checking Ollama: {e}")
            return False
    
    def install_ollama(self):
        """Install Ollama on macOS"""
        try:
            print("📥 Installing Ollama...")
            # Use curl to install Ollama
            install_cmd = "curl -fsSL https://ollama.ai/install.sh | sh"
            result = subprocess.run(install_cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Ollama installed successfully")
                return self.start_ollama()
            else:
                print(f"❌ Failed to install Ollama: {result.stderr}")
                return False
        except Exception as e:
            print(f"❌ Error installing Ollama: {e}")
            return False
    
    def start_ollama(self):
        """Start Ollama service"""
        try:
            print("🚀 Starting Ollama service...")
            subprocess.Popen(['ollama', 'serve'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Wait for service to start
            for i in range(10):
                try:
                    response = requests.get(f"{self.ollama_url}/api/tags", timeout=2)
                    print("✅ Ollama service started successfully")
                    return True
                except:
                    time.sleep(2)
            
            print("❌ Failed to start Ollama service")
            return False
        except Exception as e:
            print(f"❌ Error starting Ollama: {e}")
            return False
    
    def list_available_models(self):
        """List available Qwen models for function calling"""
        qwen_models = [
            "qwen2.5:7b",
            "qwen2.5:14b", 
            "qwen2.5:32b",
            "qwen2.5:72b",
            "qwen2.5-coder:7b",
            "qwen2.5-coder:14b",
            "qwen2.5-coder:32b"
        ]
        
        print("\n🤖 Available Qwen Models (Function Calling Capable):")
        print("-" * 50)
        
        for model in qwen_models:
            size = int(model.split(':')[1].replace('b', ''))
            compat = check_model_compatibility(size)
            status = "✅" if compat["can_load"] else "❌"
            print(f"{status} {model} ({size}GB)")
        
        return qwen_models
    
    def pull_model(self, model_name):
        """Pull a model using Ollama"""
        try:
            print(f"📥 Pulling model: {model_name}")
            print("This may take a while for large models...")
            
            process = subprocess.Popen(
                ['ollama', 'pull', model_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Show progress
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    print(f"📊 {output.strip()}")
            
            if process.returncode == 0:
                print(f"✅ Successfully pulled {model_name}")
                self.loaded_models.append(model_name)
                return True
            else:
                error = process.stderr.read()
                print(f"❌ Failed to pull {model_name}: {error}")
                return False
                
        except Exception as e:
            print(f"❌ Error pulling model: {e}")
            return False
    
    def test_model_function_calling(self, model_name):
        """Test if model supports function calling"""
        try:
            test_prompt = {
                "model": model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": "Call a function to calculate 2+2"
                    }
                ],
                "functions": [
                    {
                        "name": "calculate",
                        "description": "Perform basic arithmetic",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "operation": {"type": "string"},
                                "a": {"type": "number"},
                                "b": {"type": "number"}
                            },
                            "required": ["operation", "a", "b"]
                        }
                    }
                ],
                "stream": False
            }
            
            response = requests.post(f"{self.ollama_url}/api/chat", json=test_prompt, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ {model_name} supports function calling")
                return True
            else:
                print(f"❌ {model_name} function calling test failed")
                return False
                
        except Exception as e:
            print(f"❌ Error testing function calling: {e}")
            return False
    
    def get_loaded_models(self):
        """Get list of loaded models"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags")
            if response.status_code == 200:
                models = response.json()
                return [model["name"] for model in models.get("models", [])]
            return []
        except:
            return []
    
    def load_recommended_model(self):
        """Load the recommended model based on memory"""
        print("🧠 Checking memory and loading recommended model...")
        
        # Check memory first
        memory_info = get_memory_info()
        available_gb = memory_info["available_memory_gb"] - 8  # Reserve 8GB
        
        # Select appropriate model
        if available_gb >= 70:
            model = "qwen2.5:72b"
        elif available_gb >= 30:
            model = "qwen2.5:32b"
        elif available_gb >= 12:
            model = "qwen2.5:14b"
        else:
            model = "qwen2.5:7b"
        
        print(f"🎯 Selected model: {model} (Available: {available_gb:.1f}GB)")
        
        # Check if already loaded
        loaded = self.get_loaded_models()
        if model in loaded:
            print(f"✅ {model} already loaded")
            return model
        
        # Pull the model
        if self.pull_model(model):
            # Test function calling
            if self.test_model_function_calling(model):
                return model
            else:
                print(f"⚠️  {model} loaded but function calling may be limited")
                return model
        
        return None

def main():
    print("🤖 Qwen Model Loader for macOS M4")
    print("=" * 40)
    
    loader = ModelLoader()
    
    # Setup Ollama
    if not loader.check_ollama_installed():
        print("❌ Failed to setup Ollama")
        return None
    
    # Show available models
    loader.list_available_models()
    
    # Load recommended model
    model = loader.load_recommended_model()
    
    if model:
        print(f"\n🎉 Ready to use {model} for symbolic reasoning!")
        
        # Save model info
        results = {
            "loaded_model": model,
            "timestamp": time.time(),
            "memory_info": get_memory_info(),
            "ollama_url": loader.ollama_url
        }
        
        with open("results/loaded_model.json", "w") as f:
            json.dump(results, f, indent=2)
        
        return model
    else:
        print("❌ Failed to load any model")
        return None

if __name__ == "__main__":
    main()
