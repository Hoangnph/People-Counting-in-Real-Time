#!/usr/bin/env python3
"""Test camera integration functionality."""

import pytest
import subprocess
import os
from pathlib import Path
from test_helpers import update_config, run_with_timeout

class TestCameraIntegration:
    """Test camera integration and video input handling."""

    def test_camera_index_0(self):
        """Test with camera index 0 (default webcam)."""
        # Update config to use camera index 0
        config_updates = {
            'video': {'input_url': 0}
        }
        
        # Create temp config
        temp_config = 'config/temp_camera_test.json'
        update_config(temp_config, config_updates)
        
        try:
            # Run with timeout to avoid hanging
            result = run_with_timeout([
                'python', 'legacy/old_scripts/people_counter.py',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--config', temp_config
            ], timeout=10)
            
            # Should either succeed or fail gracefully (not hang)
            assert not result['timeout'], "Camera test should not hang"
            
        finally:
            # Cleanup
            if os.path.exists(temp_config):
                os.remove(temp_config)

    def test_camera_index_invalid(self):
        """Test with invalid camera index (should fail gracefully)."""
        config_updates = {
            'video': {'input_url': 99}  # Invalid camera index
        }
        
        temp_config = 'config/temp_invalid_camera.json'
        update_config(temp_config, config_updates)
        
        try:
            result = run_with_timeout([
                'python', 'legacy/old_scripts/people_counter.py',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--config', temp_config
            ], timeout=10)
            
            # Should fail gracefully, not hang
            assert not result['timeout'], "Invalid camera test should not hang"
            assert not result['success'], "Invalid camera should fail"
            
        finally:
            if os.path.exists(temp_config):
                os.remove(temp_config)

    def test_video_file_input(self):
        """Test with video file input."""
        video_path = 'data/videos/test_1.mp4'
        
        if not os.path.exists(video_path):
            pytest.skip(f"Test video not found: {video_path}")
        
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--prototxt', 'detector/MobileNetSSD_deploy.prototxt',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', video_path,
            '--output', 'temp_camera_test_output.mp4'
        ], timeout=60)
        
        # Should succeed with video file
        assert result['success'], f"Video file test failed: {result['stderr']}"
        
        # Cleanup
        if os.path.exists('temp_camera_test_output.mp4'):
            os.remove('temp_camera_test_output.mp4')

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
