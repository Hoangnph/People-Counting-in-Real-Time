"""
Unit Tests for Gender & Age Detection

Comprehensive test suite for the demographics detection system.
"""

import unittest
import numpy as np
import cv2
import os
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Import modules to test
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.detectors.gender_age_detector import GenderAgeDetector
from src.models.demographics import DemographicsResult, FaceDetection, DemographicsHistory
from src.trackers.base import TrackableObject
from src.utils.demographics_logger import DemographicsLogger
from src.config.demographics_config import load_config, validate_config
from src.detectors.constants import AGE_LIST, GENDER_LIST, MODEL_MEAN_VALUES


class TestDemographicsResult(unittest.TestCase):
    """Test DemographicsResult data class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.valid_result = DemographicsResult(
            gender='Male',
            gender_confidence=0.85,
            age_range='(25-32)',
            age_confidence=0.78,
            face_bbox=(100, 100, 200, 200),
            detection_quality=0.82
        )
    
    def test_valid_result(self):
        """Test valid demographics result."""
        self.assertTrue(self.valid_result.is_valid())
        self.assertEqual(self.valid_result.gender, 'Male')
        self.assertEqual(self.valid_result.age_range, '(25-32)')
    
    def test_invalid_result(self):
        """Test invalid demographics result."""
        invalid_result = DemographicsResult(
            gender='Unknown',
            gender_confidence=0.3,
            age_range='Invalid',
            age_confidence=0.2,
            face_bbox=(100, 100, 200, 200),
            detection_quality=0.25
        )
        self.assertFalse(invalid_result.is_valid())
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        result_dict = self.valid_result.to_dict()
        self.assertIsInstance(result_dict, dict)
        self.assertEqual(result_dict['gender'], 'Male')
        self.assertEqual(result_dict['age_range'], '(25-32)')
    
    def test_to_json(self):
        """Test conversion to JSON."""
        json_str = self.valid_result.to_json()
        self.assertIsInstance(json_str, str)
        self.assertIn('Male', json_str)
        self.assertIn('(25-32)', json_str)


class TestFaceDetection(unittest.TestCase):
    """Test FaceDetection data class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.face = FaceDetection(
            bbox=(100, 100, 200, 200),
            confidence=0.85
        )
    
    def test_face_properties(self):
        """Test face detection properties."""
        self.assertEqual(self.face.center, (150, 150))
        self.assertEqual(self.face.area, 10000)
        self.assertEqual(self.face.width, 100)
        self.assertEqual(self.face.height, 100)
    
    def test_valid_size(self):
        """Test face size validation."""
        self.assertTrue(self.face.is_valid_size())
        
        # Test invalid sizes
        small_face = FaceDetection(bbox=(100, 100, 120, 120), confidence=0.8)
        self.assertFalse(small_face.is_valid_size())


class TestDemographicsHistory(unittest.TestCase):
    """Test DemographicsHistory class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.history = DemographicsHistory()
        
        self.result1 = DemographicsResult(
            gender='Male', gender_confidence=0.8,
            age_range='(25-32)', age_confidence=0.7,
            face_bbox=(0, 0, 100, 100), detection_quality=0.75
        )
        
        self.result2 = DemographicsResult(
            gender='Male', gender_confidence=0.9,
            age_range='(25-32)', age_confidence=0.8,
            face_bbox=(0, 0, 100, 100), detection_quality=0.85
        )
    
    def test_add_result(self):
        """Test adding results to history."""
        self.history.add_result(self.result1)
        self.assertEqual(len(self.history), 1)
        
        self.history.add_result(self.result2)
        self.assertEqual(len(self.history), 2)
    
    def test_get_best_result_highest_confidence(self):
        """Test getting best result by highest confidence."""
        self.history.add_result(self.result1)
        self.history.add_result(self.result2)
        
        best = self.history.get_best_result('highest_confidence')
        self.assertEqual(best.detection_quality, 0.85)
    
    def test_get_best_result_most_recent(self):
        """Test getting most recent result."""
        self.history.add_result(self.result1)
        self.history.add_result(self.result2)
        
        best = self.history.get_best_result('most_recent')
        self.assertEqual(best.detection_quality, 0.85)
    
    def test_max_history_size(self):
        """Test maximum history size limit."""
        # Add more results than max size
        for i in range(15):
            result = DemographicsResult(
                gender='Male', gender_confidence=0.8,
                age_range='(25-32)', age_confidence=0.7,
                face_bbox=(0, 0, 100, 100), detection_quality=0.75
            )
            self.history.add_result(result)
        
        self.assertEqual(len(self.history), 10)  # Should be limited to max_history_size


class TestTrackableObject(unittest.TestCase):
    """Test TrackableObject with demographics."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.trackable_obj = TrackableObject(1, (100, 100), "person")
        
        self.demographics_result = DemographicsResult(
            gender='Female', gender_confidence=0.9,
            age_range='(15-20)', age_confidence=0.85,
            face_bbox=(0, 0, 100, 100), detection_quality=0.875
        )
    
    def test_add_demographics(self):
        """Test adding demographics to trackable object."""
        self.trackable_obj.add_demographics(self.demographics_result)
        
        self.assertTrue(self.trackable_obj.has_demographics())
        self.assertEqual(self.trackable_obj.best_demographics.gender, 'Female')
    
    def test_get_consensus_demographics(self):
        """Test getting consensus demographics."""
        self.trackable_obj.add_demographics(self.demographics_result)
        
        consensus = self.trackable_obj.get_consensus_demographics()
        self.assertIsNotNone(consensus)
        self.assertEqual(consensus.gender, 'Female')
    
    def test_get_demographics_summary(self):
        """Test getting demographics summary."""
        self.trackable_obj.add_demographics(self.demographics_result)
        
        summary = self.trackable_obj.get_demographics_summary()
        self.assertTrue(summary['has_demographics'])
        self.assertEqual(summary['gender'], 'Female')
        self.assertEqual(summary['age_range'], '(15-20)')


class TestDemographicsLogger(unittest.TestCase):
    """Test DemographicsLogger class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary directory for test logs
        self.temp_dir = tempfile.mkdtemp()
        self.primary_csv = os.path.join(self.temp_dir, 'primary.csv')
        self.analytics_csv = os.path.join(self.temp_dir, 'analytics.csv')
        
        self.logger = DemographicsLogger(self.primary_csv, self.analytics_csv)
        
        self.demographics_result = DemographicsResult(
            gender='Male', gender_confidence=0.8,
            age_range='(25-32)', age_confidence=0.7,
            face_bbox=(100, 100, 200, 200), detection_quality=0.75
        )
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_log_counting_event(self):
        """Test logging counting event."""
        event_data = {
            'move_in': 1,
            'in_time': '2025-01-01T10:00:00',
            'move_out': 0,
            'out_time': ''
        }
        
        self.logger.log_counting_event(event_data, self.demographics_result)
        
        # Check if file was created and has content
        self.assertTrue(os.path.exists(self.primary_csv))
        
        with open(self.primary_csv, 'r') as f:
            content = f.read()
            self.assertIn('Male', content)
            self.assertIn('(25-32)', content)
    
    def test_log_analytics(self):
        """Test logging analytics data."""
        self.logger.log_analytics(
            object_id=1,
            demographics=self.demographics_result,
            frame_number=100,
            direction='in',
            processing_time=0.05
        )
        
        # Check if file was created and has content
        self.assertTrue(os.path.exists(self.analytics_csv))
        
        with open(self.analytics_csv, 'r') as f:
            content = f.read()
            self.assertIn('Male', content)
            self.assertIn('(25-32)', content)
    
    def test_get_log_statistics(self):
        """Test getting log statistics."""
        # Log some data first
        self.logger.log_counting_event({'move_in': 1, 'in_time': '2025-01-01T10:00:00', 'move_out': 0, 'out_time': ''}, self.demographics_result)
        
        stats = self.logger.get_log_statistics()
        self.assertIn('primary_csv_rows', stats)
        self.assertIn('analytics_csv_rows', stats)
        self.assertEqual(stats['primary_csv_rows'], 1)


class TestGenderAgeDetector(unittest.TestCase):
    """Test GenderAgeDetector class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create temporary model directory
        self.temp_dir = tempfile.mkdtemp()
        self.detector = GenderAgeDetector(model_dir=self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_initialization(self):
        """Test detector initialization."""
        self.assertEqual(self.detector.model_dir, self.temp_dir)
        self.assertFalse(self.detector.models_loaded)
        self.assertIsNone(self.detector.load_error)
    
    def test_load_models_failure(self):
        """Test model loading failure."""
        success = self.detector.load_models()
        self.assertFalse(success)
        self.assertIsNotNone(self.detector.load_error)
    
    @patch('cv2.dnn.readNetFromTensorflow')
    @patch('cv2.dnn.readNetFromCaffe')
    def test_load_models_success(self, mock_caffe, mock_tensorflow):
        """Test successful model loading."""
        # Mock the model loading
        mock_tensorflow.return_value = Mock()
        mock_caffe.return_value = Mock()
        
        # Create dummy model files
        os.makedirs(os.path.join(self.temp_dir, 'face_detection'), exist_ok=True)
        os.makedirs(os.path.join(self.temp_dir, 'gender_classification'), exist_ok=True)
        os.makedirs(os.path.join(self.temp_dir, 'age_classification'), exist_ok=True)
        
        # Create dummy files
        dummy_files = [
            'face_detection/opencv_face_detector.pbtxt',
            'face_detection/opencv_face_detector_uint8.pb',
            'gender_classification/gender_deploy.prototxt',
            'gender_classification/gender_net.caffemodel',
            'age_classification/age_deploy.prototxt',
            'age_classification/age_net.caffemodel'
        ]
        
        for file_path in dummy_files:
            with open(os.path.join(self.temp_dir, file_path), 'w') as f:
                f.write('dummy content')
        
        success = self.detector.load_models()
        self.assertTrue(success)
        self.assertTrue(self.detector.models_loaded)
    
    def test_detect_faces_no_models(self):
        """Test face detection without loaded models."""
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        faces = self.detector.detect_faces(frame)
        self.assertEqual(len(faces), 0)
    
    def test_predict_demographics_no_models(self):
        """Test demographics prediction without loaded models."""
        face_roi = np.zeros((100, 100, 3), dtype=np.uint8)
        result = self.detector.predict_demographics(face_roi)
        self.assertIsNone(result)
    
    def test_get_statistics(self):
        """Test getting detector statistics."""
        stats = self.detector.get_statistics()
        self.assertIn('total_detections', stats)
        self.assertIn('successful_detections', stats)
        self.assertIn('models_loaded', stats)
    
    def test_is_ready(self):
        """Test readiness check."""
        self.assertFalse(self.detector.is_ready())


class TestConfiguration(unittest.TestCase):
    """Test configuration module."""
    
    def test_load_config_default(self):
        """Test loading default configuration."""
        config = load_config()
        self.assertIn('enabled', config)
        self.assertIn('skip_frames', config)
        self.assertIn('model_dir', config)
    
    def test_load_config_environment(self):
        """Test loading environment-specific configuration."""
        config = load_config('development')
        self.assertIn('log_level', config)
    
    def test_validate_config_valid(self):
        """Test validating valid configuration."""
        config = {
            'model_dir': 'models/test',
            'skip_frames': 30,
            'face_confidence_threshold': 0.7,
            'consensus_strategy': 'highest_confidence'
        }
        
        is_valid, errors = validate_config(config)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)
    
    def test_validate_config_invalid(self):
        """Test validating invalid configuration."""
        config = {
            'skip_frames': -1,  # Invalid
            'face_confidence_threshold': 1.5,  # Invalid
            'consensus_strategy': 'invalid_strategy'  # Invalid
        }
        
        is_valid, errors = validate_config(config)
        self.assertFalse(is_valid)
        self.assertGreater(len(errors), 0)


class TestConstants(unittest.TestCase):
    """Test constants module."""
    
    def test_age_list(self):
        """Test age list constants."""
        self.assertIsInstance(AGE_LIST, list)
        self.assertEqual(len(AGE_LIST), 8)
        self.assertIn('(25-32)', AGE_LIST)
    
    def test_gender_list(self):
        """Test gender list constants."""
        self.assertIsInstance(GENDER_LIST, list)
        self.assertEqual(len(GENDER_LIST), 2)
        self.assertIn('Male', GENDER_LIST)
        self.assertIn('Female', GENDER_LIST)
    
    def test_model_mean_values(self):
        """Test model mean values."""
        self.assertIsInstance(MODEL_MEAN_VALUES, tuple)
        self.assertEqual(len(MODEL_MEAN_VALUES), 3)
        self.assertTrue(all(isinstance(x, float) for x in MODEL_MEAN_VALUES))


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete system."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        shutil.rmtree(self.temp_dir)
    
    def test_end_to_end_workflow(self):
        """Test complete end-to-end workflow."""
        # This would be a more comprehensive test that tests the entire pipeline
        # For now, we'll test the basic workflow components
        
        # Test configuration loading
        config = load_config('development')
        self.assertIsInstance(config, dict)
        
        # Test demographics result creation
        result = DemographicsResult(
            gender='Male', gender_confidence=0.8,
            age_range='(25-32)', age_confidence=0.7,
            face_bbox=(100, 100, 200, 200), detection_quality=0.75
        )
        self.assertTrue(result.is_valid())
        
        # Test trackable object with demographics
        trackable_obj = TrackableObject(1, (150, 150), "person")
        trackable_obj.add_demographics(result)
        self.assertTrue(trackable_obj.has_demographics())


if __name__ == '__main__':
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_classes = [
        TestDemographicsResult,
        TestFaceDetection,
        TestDemographicsHistory,
        TestTrackableObject,
        TestDemographicsLogger,
        TestGenderAgeDetector,
        TestConfiguration,
        TestConstants,
        TestIntegration
    ]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    print(f"{'='*50}")
