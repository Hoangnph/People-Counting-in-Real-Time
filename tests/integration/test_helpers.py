#!/usr/bin/env python3
"""Helper functions for integration tests."""

import json
import subprocess
import time
import psutil
import os
from pathlib import Path

def update_config(config_path, updates):
    """Update a JSON configuration file with new values."""
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Deep update nested dictionaries
        for key, value in updates.items():
            if isinstance(value, dict) and key in config:
                config[key].update(value)
            else:
                config[key] = value
        
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        return True
    except Exception as e:
        print(f"Error updating config: {e}")
        return False

def measure_fps(video_path, config_updates=None):
    """Measure FPS of the main.py script."""
    # Create temporary config if updates provided
    temp_config = None
    if config_updates:
        temp_config = 'config/temp_config.json'
        update_config(temp_config, config_updates)
    
    try:
        cmd = ['python', 'main.py', '--input', video_path]
        if temp_config:
            cmd.extend(['--config', temp_config])
        
        start_time = time.time()
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        elapsed_time = time.time() - start_time
        
        # Parse FPS from output
        fps = 0
        for line in result.stdout.split('\n'):
            if 'FPS' in line or 'fps' in line:
                try:
                    fps = float(line.split(':')[1].strip().split()[0])
                    break
                except:
                    pass
        
        return {
            'fps': fps,
            'success': result.returncode == 0,
            'elapsed_time': elapsed_time,
            'stdout': result.stdout,
            'stderr': result.stderr
        }
    
    except subprocess.TimeoutExpired:
        return {'fps': 0, 'success': False, 'error': 'timeout'}
    except Exception as e:
        return {'fps': 0, 'success': False, 'error': str(e)}
    finally:
        # Cleanup temp config
        if temp_config and os.path.exists(temp_config):
            os.remove(temp_config)

def verify_csv_output(csv_path, expected_columns):
    """Verify CSV output file has expected columns and data."""
    try:
        if not os.path.exists(csv_path):
            return False, "CSV file does not exist"
        
        with open(csv_path, 'r') as f:
            lines = f.readlines()
        
        if len(lines) < 2:  # Header + at least 1 data row
            return False, "CSV file has insufficient data"
        
        header = lines[0].strip().split(',')
        missing_columns = [col for col in expected_columns if col not in header]
        
        if missing_columns:
            return False, f"Missing columns: {missing_columns}"
        
        return True, "CSV format verified"
    
    except Exception as e:
        return False, f"Error reading CSV: {e}"

def compare_counting_results(result1, result2, tolerance=0):
    """Compare counting results between two runs."""
    try:
        # Extract counting data from results
        def extract_counts(result):
            if isinstance(result, dict):
                return {
                    'total_in': result.get('total_in', 0),
                    'total_out': result.get('total_out', 0),
                    'net_count': result.get('net_count', 0)
                }
            return {'total_in': 0, 'total_out': 0, 'net_count': 0}
        
        counts1 = extract_counts(result1)
        counts2 = extract_counts(result2)
        
        differences = {}
        for key in ['total_in', 'total_out', 'net_count']:
            diff = abs(counts1[key] - counts2[key])
            differences[key] = diff
        
        max_diff = max(differences.values())
        
        return {
            'match': max_diff <= tolerance,
            'differences': differences,
            'max_difference': max_diff,
            'tolerance': tolerance
        }
    
    except Exception as e:
        return {
            'match': False,
            'error': str(e)
        }

def monitor_memory(duration_seconds=60):
    """Monitor memory usage of the current process."""
    process = psutil.Process()
    memory_samples = []
    
    start_time = time.time()
    while time.time() - start_time < duration_seconds:
        memory_mb = process.memory_info().rss / 1024 / 1024
        memory_samples.append(memory_mb)
        time.sleep(1)
    
    if memory_samples:
        return {
            'avg_memory': sum(memory_samples) / len(memory_samples),
            'peak_memory': max(memory_samples),
            'min_memory': min(memory_samples),
            'samples': len(memory_samples)
        }
    else:
        return {'avg_memory': 0, 'peak_memory': 0, 'min_memory': 0, 'samples': 0}

def run_with_timeout(cmd, timeout=300):
    """Run a command with timeout and return results."""
    try:
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            timeout=timeout
        )
        return {
            'success': result.returncode == 0,
            'returncode': result.returncode,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'timeout': False
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'returncode': -1,
            'stdout': '',
            'stderr': f'Command timed out after {timeout} seconds',
            'timeout': True
        }
    except Exception as e:
        return {
            'success': False,
            'returncode': -1,
            'stdout': '',
            'stderr': str(e),
            'timeout': False
        }

if __name__ == '__main__':
    # Test the helper functions
    print("Testing helper functions...")
    
    # Test config update
    test_config = {'test': {'value': 1}}
    with open('test_config.json', 'w') as f:
        json.dump(test_config, f)
    
    success = update_config('test_config.json', {'test': {'new_value': 2}})
    print(f"Config update test: {'PASS' if success else 'FAIL'}")
    
    # Cleanup
    os.remove('test_config.json')
    print("Helper functions test completed!")
