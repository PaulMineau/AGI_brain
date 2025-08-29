#!/usr/bin/env python3
"""
Memory Check Script for Qwen Model Loading
Checks available RAM before loading models on macOS M4 system
"""

import psutil
import json
import sys
from datetime import datetime

def get_memory_info():
    """Get detailed memory information"""
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    memory_info = {
        "timestamp": datetime.now().isoformat(),
        "total_memory_gb": round(memory.total / (1024**3), 2),
        "available_memory_gb": round(memory.available / (1024**3), 2),
        "used_memory_gb": round(memory.used / (1024**3), 2),
        "memory_percent": memory.percent,
        "swap_total_gb": round(swap.total / (1024**3), 2),
        "swap_used_gb": round(swap.used / (1024**3), 2),
        "swap_percent": swap.percent
    }
    
    return memory_info

def check_model_compatibility(model_size_gb):
    """Check if system has enough memory for the model"""
    memory_info = get_memory_info()
    available_gb = memory_info["available_memory_gb"]
    
    # Reserve 8GB for system processes
    usable_memory = available_gb - 8
    
    can_load = usable_memory >= model_size_gb
    
    return {
        "can_load": can_load,
        "available_for_model": usable_memory,
        "required": model_size_gb,
        "recommendation": get_recommendation(usable_memory)
    }

def get_recommendation(available_gb):
    """Get model size recommendations based on available memory"""
    if available_gb >= 70:
        return "Can load 70B+ models"
    elif available_gb >= 32:
        return "Can load 32B models safely"
    elif available_gb >= 14:
        return "Can load 14B models safely"
    elif available_gb >= 7:
        return "Can load 7B models safely"
    else:
        return "Consider smaller models or free up memory"

def main():
    print("🧠 MacBook M4 Memory Check for Qwen Models")
    print("=" * 50)
    
    memory_info = get_memory_info()
    
    print(f"Total Memory: {memory_info['total_memory_gb']} GB")
    print(f"Available Memory: {memory_info['available_memory_gb']} GB")
    print(f"Used Memory: {memory_info['used_memory_gb']} GB ({memory_info['memory_percent']:.1f}%)")
    print(f"Swap Usage: {memory_info['swap_used_gb']} GB / {memory_info['swap_total_gb']} GB")
    
    print("\n📊 Model Compatibility Check:")
    print("-" * 30)
    
    # Common Qwen model sizes
    models = {
        "Qwen2.5-7B": 7,
        "Qwen2.5-14B": 14,
        "Qwen2.5-32B": 32,
        "Qwen2.5-72B": 72
    }
    
    recommendations = []
    for model_name, size_gb in models.items():
        compat = check_model_compatibility(size_gb)
        status = "✅" if compat["can_load"] else "❌"
        print(f"{status} {model_name} ({size_gb}GB): {compat['recommendation']}")
        
        recommendations.append({
            "model": model_name,
            "size_gb": size_gb,
            "compatible": compat["can_load"],
            "recommendation": compat["recommendation"]
        })
    
    # Save results
    results = {
        "memory_info": memory_info,
        "model_recommendations": recommendations
    }
    
    with open("results/memory_check.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n💾 Results saved to results/memory_check.json")
    
    # Return the largest compatible model
    compatible_models = [r for r in recommendations if r["compatible"]]
    if compatible_models:
        largest = max(compatible_models, key=lambda x: x["size_gb"])
        print(f"\n🎯 Recommended model: {largest['model']}")
        return largest["model"]
    else:
        print("\n⚠️  No compatible models found. Consider freeing up memory.")
        return None

if __name__ == "__main__":
    main()
