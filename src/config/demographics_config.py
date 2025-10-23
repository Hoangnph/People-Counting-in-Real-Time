"""
Demographics Configuration Module

Contains all configuration settings for the demographics detection system.
"""

import os
from typing import Dict, Any, Optional

# Default configuration
DEMOGRAPHICS_CONFIG = {
    "ENABLED": True,
    "FACE_CONFIDENCE_THRESHOLD": 0.8,  # 0.7 → 0.8
    "GENDER_AGE_CONFIDENCE_THRESHOLD": 0.8,  # 0.7 → 0.8
    "SKIP_FRAMES": 30,
    "CONSENSUS_THRESHOLD": 5,  # 2 → 5
    "CONSENSUS_RATIO": 0.7,  # NEW
    "TEMPORAL_VALIDATION": True,  # NEW
    "GENDER_CONSISTENCY_THRESHOLD": 0.7,  # NEW
    "USE_IOU_TRACKING": True,  # NEW
    "IOU_THRESHOLD": 0.3,  # NEW
    "MAX_MISSED_FRAMES": 30,  # NEW
    "PREDICTION_ENABLED": True,  # NEW
}

# Environment-specific configurations
ENVIRONMENT_CONFIGS = {
    'development': {
        'log_level': 'DEBUG',
        'skip_frames': 15,  # More frequent detection for testing
        'max_demographics_history': 5
    },
    
    'staging': {
        'log_level': 'INFO',
        'skip_frames': 30,
        'max_demographics_history': 10
    },
    
    'production': {
        'log_level': 'WARNING',
        'skip_frames': 30,
        'max_demographics_history': 10,
        'graceful_degradation': True,
        'fallback_to_no_demographics': True
    }
}

# Feature flags
FEATURE_FLAGS = {
    'demographics_enabled': True,
    'face_quality_check': True,
    'consensus_voting': True,
    'analytics_logging': True,
    'performance_monitoring': False,  # Phase 2
    'gpu_acceleration': False,        # Phase 3
    'batch_processing': False,        # Phase 3
    'async_processing': False        # Phase 3
}

# Privacy and security settings
PRIVACY_CONFIG = {
    'anonymize_data': False,  # Don't store face images
    'data_retention_days': 90,
    'gdpr_compliant': True,
    'audit_logging': True,
    'encrypt_logs': False  # Phase 2
}

# Model validation settings
MODEL_VALIDATION = {
    'check_model_integrity': True,
    'verify_checksums': False,  # Will be enabled after first download
    'model_timeout_seconds': 30,
    'retry_model_loading': True
}

# Performance monitoring thresholds
PERFORMANCE_THRESHOLDS = {
    'fps_warning_threshold': 15,
    'fps_critical_threshold': 10,
    'memory_warning_threshold_mb': 1536,  # 1.5GB
    'memory_critical_threshold_mb': 2048,  # 2GB
    'detection_latency_warning_ms': 100,
    'detection_latency_critical_ms': 200
}

def load_config(environment: Optional[str] = None) -> Dict[str, Any]:
    """
    Load configuration for the specified environment.
    
    Args:
        environment: Environment name ('development', 'staging', 'production')
        
    Returns:
        Configuration dictionary
    """
    # Get environment from parameter or environment variable
    if environment is None:
        environment = os.getenv('APP_ENV', 'development')
    
    # Start with default config
    config = DEMOGRAPHICS_CONFIG.copy()
    
    # Apply environment-specific overrides
    if environment in ENVIRONMENT_CONFIGS:
        env_config = ENVIRONMENT_CONFIGS[environment]
        
        # Deep merge configuration
        for key, value in env_config.items():
            if isinstance(value, dict) and key in config and isinstance(config[key], dict):
                config[key].update(value)
            else:
                config[key] = value
    
    # Apply environment variables overrides
    config = _apply_env_overrides(config)
    
    return config

def _apply_env_overrides(config: Dict[str, Any]) -> Dict[str, Any]:
    """Apply environment variable overrides to configuration."""
    
    # Model directory
    if os.getenv('DEMOGRAPHICS_MODEL_DIR'):
        config['model_dir'] = os.getenv('DEMOGRAPHICS_MODEL_DIR')
    
    # Skip frames
    if os.getenv('DEMOGRAPHICS_SKIP_FRAMES'):
        try:
            config['skip_frames'] = int(os.getenv('DEMOGRAPHICS_SKIP_FRAMES'))
        except ValueError:
            pass
    
    # Face confidence threshold
    if os.getenv('DEMOGRAPHICS_FACE_CONFIDENCE'):
        try:
            config['face_confidence_threshold'] = float(os.getenv('DEMOGRAPHICS_FACE_CONFIDENCE'))
        except ValueError:
            pass
    
    # Log level
    if os.getenv('DEMOGRAPHICS_LOG_LEVEL'):
        config['logging']['log_level'] = os.getenv('DEMOGRAPHICS_LOG_LEVEL')
    
    # Enable/disable demographics
    if os.getenv('DEMOGRAPHICS_ENABLED'):
        config['enabled'] = os.getenv('DEMOGRAPHICS_ENABLED').lower() in ('true', '1', 'yes', 'on')
    
    return config

def validate_config(config: Dict[str, Any]) -> tuple[bool, list[str]]:
    """
    Validate configuration settings.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Tuple of (is_valid, error_messages)
    """
    errors = []
    
    # Check required settings
    required_settings = ['model_dir', 'skip_frames', 'face_confidence_threshold']
    for setting in required_settings:
        if setting not in config:
            errors.append(f"Missing required setting: {setting}")
    
    # Validate skip_frames
    if 'skip_frames' in config:
        skip_frames = config['skip_frames']
        if not isinstance(skip_frames, int) or skip_frames < 1:
            errors.append("skip_frames must be a positive integer")
    
    # Validate confidence threshold
    if 'face_confidence_threshold' in config:
        threshold = config['face_confidence_threshold']
        if not isinstance(threshold, (int, float)) or not (0 <= threshold <= 1):
            errors.append("face_confidence_threshold must be between 0 and 1")
    
    # Validate model directory
    if 'model_dir' in config:
        model_dir = config['model_dir']
        if not isinstance(model_dir, str) or not model_dir:
            errors.append("model_dir must be a non-empty string")
    
    # Validate consensus strategy
    if 'consensus_strategy' in config:
        strategy = config['consensus_strategy']
        valid_strategies = ['highest_confidence', 'most_recent', 'majority_vote']
        if strategy not in valid_strategies:
            errors.append(f"consensus_strategy must be one of: {valid_strategies}")
    
    return len(errors) == 0, errors

def get_feature_flag(flag_name: str) -> bool:
    """
    Get feature flag value.
    
    Args:
        flag_name: Name of the feature flag
        
    Returns:
        Feature flag value
    """
    return FEATURE_FLAGS.get(flag_name, False)

def set_feature_flag(flag_name: str, value: bool) -> None:
    """
    Set feature flag value.
    
    Args:
        flag_name: Name of the feature flag
        value: New value
    """
    FEATURE_FLAGS[flag_name] = value

def get_performance_threshold(threshold_name: str) -> float:
    """
    Get performance threshold value.
    
    Args:
        threshold_name: Name of the threshold
        
    Returns:
        Threshold value
    """
    return PERFORMANCE_THRESHOLDS.get(threshold_name, 0.0)

def is_demographics_enabled() -> bool:
    """Check if demographics detection is enabled."""
    config = load_config()
    return config.get('enabled', False) and get_feature_flag('demographics_enabled')

def get_model_paths(model_dir: str) -> Dict[str, str]:
    """
    Get all model file paths.
    
    Args:
        model_dir: Base model directory
        
    Returns:
        Dictionary of model file paths
    """
    from ..detectors.constants import (
        FACE_PROTO, FACE_MODEL, AGE_PROTO, AGE_MODEL,
        GENDER_PROTO, GENDER_MODEL
    )
    
    return {
        'face_proto': os.path.join(model_dir, FACE_PROTO),
        'face_model': os.path.join(model_dir, FACE_MODEL),
        'age_proto': os.path.join(model_dir, AGE_PROTO),
        'age_model': os.path.join(model_dir, AGE_MODEL),
        'gender_proto': os.path.join(model_dir, GENDER_PROTO),
        'gender_model': os.path.join(model_dir, GENDER_MODEL)
    }

def print_config_summary(config: Dict[str, Any]) -> None:
    """Print a summary of the current configuration."""
    print("Demographics Configuration Summary")
    print("=" * 40)
    print(f"Enabled: {config.get('enabled', False)}")
    print(f"Model Directory: {config.get('model_dir', 'N/A')}")
    print(f"Skip Frames: {config.get('skip_frames', 'N/A')}")
    print(f"Face Confidence Threshold: {config.get('face_confidence_threshold', 'N/A')}")
    print(f"Consensus Strategy: {config.get('consensus_strategy', 'N/A')}")
    print(f"Log Level: {config.get('logging', {}).get('log_level', 'N/A')}")
    print(f"Primary CSV: {config.get('logging', {}).get('primary_csv', False)}")
    print(f"Analytics CSV: {config.get('logging', {}).get('analytics_csv', False)}")
    print("=" * 40)
