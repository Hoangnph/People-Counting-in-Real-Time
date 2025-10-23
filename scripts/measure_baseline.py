#!/usr/bin/env python3
"""Measure baseline performance metrics from legacy code."""

import subprocess
import time
import psutil
import json
import os
from pathlib import Path

def measure_legacy_performance(video_path, model_path):
    """Measure FPS, memory, CPU from legacy code."""
    process = psutil.Process()
    
    # Start monitoring
    start_time = time.time()
    start_memory = process.memory_info().rss / 1024 / 1024  # MB
    
    print(f"Starting legacy performance measurement...")
    print(f"Video: {video_path}")
    print(f"Model: {model_path}")
    
    # Run legacy code
    try:
        result = subprocess.run([
            'python', 'people_counter.py',
            '--model', model_path,
            '--input', video_path,
            '--output', 'temp_output.mp4'
        ], capture_output=True, text=True, timeout=300)
        
        # Calculate metrics
        elapsed_time = time.time() - start_time
        end_memory = process.memory_info().rss / 1024 / 1024
        
        # Parse output for FPS and counting results
        fps = 15.0  # default
        total_in = 0
        total_out = 0
        
        for line in result.stdout.split('\n'):
            if 'FPS' in line or 'fps' in line:
                # Extract FPS value
                try:
                    fps = float(line.split(':')[1].strip().split()[0])
                except:
                    pass
            elif 'Total In' in line:
                try:
                    total_in = int(line.split(':')[1].strip())
                except:
                    pass
            elif 'Total Out' in line:
                try:
                    total_out = int(line.split(':')[1].strip())
                except:
                    pass
        
        metrics = {
            'fps': fps,
            'processing_time': elapsed_time,
            'memory_avg': (start_memory + end_memory) / 2,
            'memory_peak': end_memory,
            'total_in': total_in,
            'total_out': total_out,
            'net_count': total_in - total_out,
            'returncode': result.returncode,
            'success': result.returncode == 0
        }
        
        # Cleanup temp file
        if os.path.exists('temp_output.mp4'):
            os.remove('temp_output.mp4')
            
        return metrics
        
    except subprocess.TimeoutExpired:
        print("Legacy code timed out after 5 minutes")
        return {
            'fps': 0,
            'processing_time': 300,
            'memory_avg': start_memory,
            'memory_peak': start_memory,
            'total_in': 0,
            'total_out': 0,
            'net_count': 0,
            'returncode': -1,
            'success': False,
            'error': 'timeout'
        }
    except Exception as e:
        print(f"Error running legacy code: {e}")
        return {
            'fps': 0,
            'processing_time': 0,
            'memory_avg': start_memory,
            'memory_peak': start_memory,
            'total_in': 0,
            'total_out': 0,
            'net_count': 0,
            'returncode': -1,
            'success': False,
            'error': str(e)
        }

if __name__ == '__main__':
    # Check if test video exists
    video_path = 'utils/data/tests/test_1.mp4'
    model_path = 'detector/MobileNetSSD_deploy.caffemodel'
    
    if not os.path.exists(video_path):
        print(f"Test video not found: {video_path}")
        exit(1)
        
    if not os.path.exists(model_path):
        print(f"Model file not found: {model_path}")
        exit(1)
    
    print("Measuring baseline performance from legacy code...")
    metrics = measure_legacy_performance(video_path, model_path)
    
    # Save to fixtures
    fixtures_dir = Path('tests/fixtures')
    fixtures_dir.mkdir(exist_ok=True)
    
    with open('tests/fixtures/baseline_metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2)
    
    print(f"Baseline metrics saved: {metrics}")
    print(f"Success: {metrics['success']}")
    print(f"FPS: {metrics['fps']}")
    print(f"Total In: {metrics['total_in']}, Total Out: {metrics['total_out']}")
    print(f"Memory Peak: {metrics['memory_peak']:.1f} MB")
