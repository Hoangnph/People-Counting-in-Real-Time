#!/usr/bin/env python3
"""Test error handling and edge cases."""

import pytest
import subprocess
import os
from pathlib import Path
from test_helpers import run_with_timeout

class TestErrorHandling:
    """Test error handling and edge cases."""

    def test_missing_model_file(self):
        """Test with non-existent model file."""
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--model', 'detector/nonexistent.caffemodel',
            '--input', 'data/videos/test_1.mp4'
        ], timeout=30)
        
        assert not result['success'], "Should fail with missing model"
        assert 'error' in result['stderr'].lower() or 'not found' in result['stderr'].lower()

    def test_missing_prototxt_file(self):
        """Test with non-existent prototxt file."""
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--prototxt', 'detector/nonexistent.prototxt',
            '--input', 'data/videos/test_1.mp4'
        ], timeout=30)
        
        assert not result['success'], "Should fail with missing prototxt"

    def test_missing_video_file(self):
        """Test with non-existent video file."""
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', 'data/videos/nonexistent.mp4'
        ], timeout=30)
        
        assert not result['success'], "Should fail with missing video"

    def test_invalid_config_file(self):
        """Test with invalid JSON config."""
        # Create invalid config
        with open('config/test_invalid.json', 'w') as f:
            f.write('{invalid json')
        
        try:
            result = run_with_timeout([
                'python', 'legacy/old_scripts/people_counter.py',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--config', 'config/test_invalid.json'
            ], timeout=30)
            
            # Should handle gracefully
            assert not result['success'], "Should fail with invalid config"
            
        finally:
            # Cleanup
            if os.path.exists('config/test_invalid.json'):
                os.remove('config/test_invalid.json')

    def test_corrupted_video_file(self):
        """Test with corrupted video file."""
        # Create corrupted video
        with open('data/videos/corrupted.mp4', 'wb') as f:
            f.write(b'corrupted data')
        
        try:
            result = run_with_timeout([
                'python', 'legacy/old_scripts/people_counter.py',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--input', 'data/videos/corrupted.mp4'
            ], timeout=30)
            
            # Should handle gracefully
            assert not result['success'], "Should fail with corrupted video"
            
        finally:
            # Cleanup
            if os.path.exists('data/videos/corrupted.mp4'):
                os.remove('data/videos/corrupted.mp4')

    def test_invalid_confidence_threshold(self):
        """Test with invalid confidence value."""
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', 'data/videos/test_1.mp4',
            '--confidence', '2.0'  # Invalid: >1.0
        ], timeout=30)
        
        # Should either reject or clamp to valid range
        # This depends on implementation - just ensure it doesn't crash
        assert not result['timeout'], "Should not hang with invalid confidence"

    def test_camera_not_found(self):
        """Test when camera index doesn't exist."""
        result = run_with_timeout([
            'python', 'legacy/old_scripts/people_counter.py',
            '--model', 'detector/MobileNetSSD_deploy.caffemodel',
            '--input', '99'  # Invalid camera index
        ], timeout=10)
        
        # Should fail gracefully
        assert not result['success'], "Should fail with invalid camera index"
        assert not result['timeout'], "Should not hang"

    def test_disk_full_simulation(self):
        """Test behavior when disk is full (output writing)."""
        # This is hard to test without actually filling disk
        # Mock or skip in CI
        pytest.skip("Requires disk full simulation")

    def test_email_credentials_invalid(self):
        """Test email alert with invalid credentials."""
        # Create config with invalid email settings
        config_content = {
            'email': {
                'send_email': 'invalid@example.com',
                'receive_email': 'test@example.com',
                'password': 'wrongpassword'
            },
            'alert': {'enabled': True, 'threshold': 1}
        }
        
        import json
        with open('config/test_invalid_email.json', 'w') as f:
            json.dump(config_content, f)
        
        try:
            result = run_with_timeout([
                'python', 'legacy/old_scripts/people_counter.py',
                '--model', 'detector/MobileNetSSD_deploy.caffemodel',
                '--input', 'data/videos/test_1.mp4',
                '--config', 'config/test_invalid_email.json'
            ], timeout=30)
            
            # Should handle email failure gracefully
            # Implementation dependent - just ensure it doesn't crash
            assert not result['timeout'], "Should not hang with invalid email"
            
        finally:
            if os.path.exists('config/test_invalid_email.json'):
                os.remove('config/test_invalid_email.json')

    def test_concurrent_access(self):
        """Test running multiple instances simultaneously."""
        # Start two instances
        # Check for file locking or race conditions
        pytest.skip("Requires concurrent execution setup")

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
