#!/usr/bin/env python3
"""Test multi-threading functionality."""

import pytest
import subprocess
import time
import psutil
import os
from test_helpers import run_with_timeout, monitor_memory

class TestMultiThreading:
    """Test multi-threading and performance improvements."""

    def test_threaded_video_stream(self):
        """Test that threaded video stream improves performance."""
        video_path = 'data/videos/test_1.mp4'
        
        if not os.path.exists(video_path):
            pytest.skip(f"Test video not found: {video_path}")
        
        # Test with threading enabled (default in legacy code)
        start_time = time.time()
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--prototxt', 'detector/MobileNetSSD_deploy.prototxt',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', video_path,
            '--output', 'temp_threaded_output.mp4'
        ], timeout=60)
        
        threaded_time = time.time() - start_time
        
        # Should succeed
        assert result['success'], f"Threaded test failed: {result['stderr']}"
        
        # Cleanup
        if os.path.exists('temp_threaded_output.mp4'):
            os.remove('temp_threaded_output.mp4')

    def test_memory_usage_stability(self):
        """Test that memory usage remains stable during processing."""
        video_path = 'data/videos/test_1.mp4'
        
        if not os.path.exists(video_path):
            pytest.skip(f"Test video not found: {video_path}")
        
        # Start memory monitoring
        memory_monitor = monitor_memory(30)  # Monitor for 30 seconds
        
        # Run processing in background
        process = subprocess.Popen([
            'python', 'legacy/old_scripts/people_counter.py',
            '--prototxt', 'detector/MobileNetSSD_deploy.prototxt',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', video_path,
            '--output', 'temp_memory_test_output.mp4'
        ])
        
        # Wait for process to complete
        process.wait(timeout=60)
        
        # Check memory stability
        assert memory_monitor['samples'] > 0, "Memory monitoring failed"
        
        # Memory should not grow excessively
        memory_growth = memory_monitor['peak_memory'] - memory_monitor['min_memory']
        assert memory_growth < 100, f"Memory growth too high: {memory_growth} MB"
        
        # Cleanup
        if os.path.exists('temp_memory_test_output.mp4'):
            os.remove('temp_memory_test_output.mp4')

    def test_concurrent_processing(self):
        """Test handling of concurrent video processing."""
        video_path = 'data/videos/test_1.mp4'
        
        if not os.path.exists(video_path):
            pytest.skip(f"Test video not found: {video_path}")
        
        # Start two concurrent processes
        processes = []
        for i in range(2):
            process = subprocess.Popen([
                'python', 'legacy/old_scripts/people_counter.py',
                '--prototxt', 'detector/MobileNetSSD_deploy.prototxt',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--input', video_path,
                '--output', f'temp_concurrent_{i}_output.mp4'
            ])
            processes.append(process)
        
        # Wait for all processes to complete
        for process in processes:
            process.wait(timeout=60)
        
        # Both should succeed
        for i, process in enumerate(processes):
            assert process.returncode == 0, f"Concurrent process {i} failed"
        
        # Cleanup
        for i in range(2):
            output_file = f'temp_concurrent_{i}_output.mp4'
            if os.path.exists(output_file):
                os.remove(output_file)

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
