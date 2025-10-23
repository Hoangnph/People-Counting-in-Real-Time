"""
Constants for Gender & Age Detection

Contains all model parameters, file paths, and configuration constants
used throughout the demographics detection system.
"""

import os
from pathlib import Path

# Age classification ranges (8 classes)
AGE_LIST = ['(0-2)', '(4-6)', '(8-12)', '(15-20)', 
            '(25-32)', '(38-43)', '(48-53)', '(60-100)']

# Gender classification (2 classes)
GENDER_LIST = ['Male', 'Female']

# Model preprocessing values (BGR mean values for normalization)
MODEL_MEAN_VALUES = (78.4263377603, 87.7689143744, 114.895847746)

# Face detection parameters
FACE_CONFIDENCE_THRESHOLD = 0.7
FACE_PADDING = 20  # pixels to add around detected face

# Model input sizes
FACE_DETECTION_SIZE = (300, 300)
GENDER_AGE_INPUT_SIZE = (227, 227)

# Model file paths (relative to model_dir)
FACE_PROTO = 'face_detection/opencv_face_detector.pbtxt'
FACE_MODEL = 'face_detection/opencv_face_detector_uint8.pb'
AGE_PROTO = 'age_classification/age_deploy.prototxt'
AGE_MODEL = 'age_classification/age_net.caffemodel'
GENDER_PROTO = 'gender_classification/gender_deploy.prototxt'
GENDER_MODEL = 'gender_classification/gender_net.caffemodel'

# Default model directory
DEFAULT_MODEL_DIR = 'models/gender_ages_detection'

# Face quality validation parameters
MIN_FACE_SIZE = (30, 30)  # minimum face dimensions
MAX_FACE_SIZE = (500, 500)  # maximum face dimensions
MIN_FACE_AREA = MIN_FACE_SIZE[0] * MIN_FACE_SIZE[1]  # minimum face area
MAX_FACE_AREA = MAX_FACE_SIZE[0] * MAX_FACE_SIZE[1]  # maximum face area

# Detection quality thresholds
MIN_GENDER_CONFIDENCE = 0.5
MIN_AGE_CONFIDENCE = 0.5
MIN_DETECTION_QUALITY = 0.6

# Skip frames configuration
DEFAULT_SKIP_FRAMES = 30
MIN_SKIP_FRAMES = 10
MAX_SKIP_FRAMES = 60

# Logging configuration
DEFAULT_LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# CSV logging configuration
PRIMARY_CSV_PATH = 'data/logs/counting_data.csv'
ANALYTICS_CSV_PATH = 'data/logs/gender_age_analytics.csv'

# Performance thresholds
TARGET_FPS = 25
MIN_ACCEPTABLE_FPS = 10
MAX_MEMORY_USAGE_MB = 2048  # 2GB

# Error codes
class ErrorCodes:
    MODEL_LOAD_FAILED = "MODEL_LOAD_FAILED"
    FACE_DETECTION_FAILED = "FACE_DETECTION_FAILED"
    DEMOGRAPHICS_PREDICTION_FAILED = "DEMOGRAPHICS_PREDICTION_FAILED"
    INVALID_FACE_SIZE = "INVALID_FACE_SIZE"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    FILE_NOT_FOUND = "FILE_NOT_FOUND"
    PERMISSION_DENIED = "PERMISSION_DENIED"

# Consensus strategy options
CONSENSUS_STRATEGIES = {
    'highest_confidence': 'highest_confidence',
    'majority_vote': 'majority_vote',
    'weighted_average': 'weighted_average'
}

DEFAULT_CONSENSUS_STRATEGY = 'highest_confidence'

# Model validation
REQUIRED_MODEL_FILES = [
    FACE_PROTO,
    FACE_MODEL,
    AGE_PROTO,
    AGE_MODEL,
    GENDER_PROTO,
    GENDER_MODEL
]

def get_model_path(model_dir, relative_path):
    """Get absolute path for model file"""
    return os.path.join(model_dir, relative_path)

def validate_model_directory(model_dir):
    """Validate that all required model files exist"""
    missing_files = []
    
    for file_path in REQUIRED_MODEL_FILES:
        full_path = get_model_path(model_dir, file_path)
        if not os.path.exists(full_path):
            missing_files.append(file_path)
    
    return missing_files

def get_model_info():
    """Get information about model files"""
    return {
        'age_classes': AGE_LIST,
        'gender_classes': GENDER_LIST,
        'face_detection_size': FACE_DETECTION_SIZE,
        'demographics_input_size': GENDER_AGE_INPUT_SIZE,
        'required_files': REQUIRED_MODEL_FILES,
        'model_mean_values': MODEL_MEAN_VALUES
    }
