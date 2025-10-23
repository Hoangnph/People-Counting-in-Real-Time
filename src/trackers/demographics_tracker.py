# src/trackers/demographics_tracker.py

import cv2
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

from src.trackers.enhanced_trackable_object import EnhancedTrackableObject
from src.detectors.huggingface_gender_classifier import HuggingFaceGenderClassifier
from src.models.demographics import DemographicsResult

logger = logging.getLogger(__name__)

class DemographicsTracker:
    """
    Demographics tracker that manages demographics detection and tracking.
    
    This class handles:
    - Face detection in tracked objects
    - Gender and age prediction
    - Demographics consensus and stability
    - Integration with existing tracking system
    """
    
    def __init__(self, 
                 face_confidence_threshold: float = 0.7,
                 gender_age_confidence_threshold: float = 0.7,
                 consensus_threshold: int = 5,
                 update_interval: int = 30):
        """
        Initialize demographics tracker.
        
        Args:
            face_confidence_threshold: Minimum confidence for face detection
            gender_age_confidence_threshold: Minimum confidence for gender/age prediction
            consensus_threshold: Number of consistent predictions needed
            update_interval: Frames between demographics updates
        """
        self.face_confidence_threshold = face_confidence_threshold
        self.gender_age_confidence_threshold = gender_age_confidence_threshold
        self.consensus_threshold = consensus_threshold
        self.update_interval = update_interval
        
        # Initialize Hugging Face gender classifier
        self.hf_classifier = HuggingFaceGenderClassifier('prithivMLmods/Gender-Classifier-Mini')
        if self.hf_classifier.load_model():
            logger.info("✅ Hugging Face gender classifier loaded successfully")
        else:
            logger.error("❌ Failed to load Hugging Face gender classifier")
        
        logger.info("DemographicsTracker initialized successfully")
    
    def update_trackable_objects(self, 
                                trackable_objects: Dict[int, EnhancedTrackableObject],
                                frame: np.ndarray,
                                frame_count: int) -> Dict[int, DemographicsResult]:
        """
        Update demographics for all trackable objects.
        
        Args:
            trackable_objects: Dictionary of trackable objects
            frame: Current video frame
            frame_count: Current frame number
            
        Returns:
            Dict[int, DemographicsResult]: Updated demographics per object ID
        """
        updated_demographics = {}
        
        for object_id, trackable_obj in trackable_objects.items():
            # Check if we should update demographics for this object
            if not trackable_obj.should_update_demographics(frame_count):
                continue
            
            # Skip if object is stale
            if trackable_obj.is_stale():
                continue
            
            # Get demographics for this object
            demographics = self._get_demographics_for_object(trackable_obj, frame)
            
            if demographics:
                # Add prediction to history
                demographics_updated = trackable_obj.add_demographics_prediction(demographics)
                
                if demographics_updated:
                    updated_demographics[object_id] = trackable_obj.final_demographics
                    logger.debug(f"Updated demographics for object {object_id}: {trackable_obj.final_demographics}")
        
        return updated_demographics
    
    def _get_demographics_for_object(
        self, 
        trackable_obj: EnhancedTrackableObject,
        frame: np.ndarray
    ) -> Optional[DemographicsResult]:
        """Get demographics using Hugging Face classifier"""
        try:
            # Extract face region from person bbox
            if trackable_obj.last_bbox and not trackable_obj.is_predicted:
                person_bbox = trackable_obj.last_bbox
            else:
                # Fallback to centroid estimation
                if not trackable_obj.centroids:
                    return None
                current_centroid = trackable_obj.centroids[-1]
                person_bbox = self._estimate_person_bbox(current_centroid, frame.shape)
            
            # Extract face ROI
            x1, y1, x2, y2 = person_bbox
            face_roi = frame[y1:y2, x1:x2]
            
            if face_roi.size == 0:
                return None
            
            # Use Hugging Face gender classifier
            gender, confidence = self.hf_classifier.predict_gender(face_roi)
            
            if confidence > 0.5:  # Minimum confidence threshold
                logger.debug(f"HF prediction for ID {trackable_obj.objectID}: {gender} (conf: {confidence:.3f})")
                return DemographicsResult(
                    gender=gender,
                    age_range="Unknown",  # Focus on gender first
                    gender_confidence=confidence,
                    age_confidence=0.0,
                    face_bbox=person_bbox,
                    detection_quality=confidence
                )
            
            return None
            
        except Exception as e:
            logger.warning(f"Error in Hugging Face demographics detection for ID {trackable_obj.objectID}: {e}")
            return None

    def _estimate_person_bbox(self, centroid: Tuple, frame_shape: Tuple) -> Tuple:
        """Estimate bbox from centroid (fallback)"""
        cx, cy = centroid
        h, w = frame_shape[:2]
        
        person_width = min(100, w // 8)
        person_height = min(150, h // 6)
        
        x1 = max(0, cx - person_width // 2)
        y1 = max(0, cy - person_height // 2)
        x2 = min(w, cx + person_width // 2)
        y2 = min(h, cy + person_height // 2)
        
        return (x1, y1, x2, y2)
    
    def get_demographics_statistics(self, 
                                  trackable_objects: Dict[int, EnhancedTrackableObject]) -> dict:
        """
        Get statistics about demographics tracking.
        
        Args:
            trackable_objects: Dictionary of trackable objects
            
        Returns:
            dict: Demographics statistics
        """
        stats = {
            'total_objects': len(trackable_objects),
            'objects_with_demographics': 0,
            'objects_with_stable_demographics': 0,
            'gender_distribution': {'Male': 0, 'Female': 0, 'Unknown': 0},
            'age_distribution': {},
            'average_confidence': 0.0,
            'total_predictions': 0
        }
        
        confidences = []
        
        for trackable_obj in trackable_objects.values():
            if trackable_obj.final_demographics:
                stats['objects_with_demographics'] += 1
                
                if trackable_obj.demographics_stable_frames > 0:
                    stats['objects_with_stable_demographics'] += 1
                
                # Gender distribution
                gender = trackable_obj.final_demographics.gender or 'Unknown'
                stats['gender_distribution'][gender] += 1
                
                # Age distribution
                age = trackable_obj.final_demographics.age_range or 'Unknown'
                stats['age_distribution'][age] = stats['age_distribution'].get(age, 0) + 1
                
                # Confidence
                if trackable_obj.demographics_confidence > 0:
                    confidences.append(trackable_obj.demographics_confidence)
            
            # Total predictions
            stats['total_predictions'] += len(trackable_obj.demographics_history)
        
        # Average confidence
        if confidences:
            stats['average_confidence'] = np.mean(confidences)
        
        return stats
    
    def cleanup_stale_objects(self, 
                             trackable_objects: Dict[int, EnhancedTrackableObject],
                             max_age_seconds: int = 60) -> List[int]:
        """
        Clean up stale trackable objects.
        
        Args:
            trackable_objects: Dictionary of trackable objects
            max_age_seconds: Maximum age in seconds
            
        Returns:
            List[int]: List of removed object IDs
        """
        stale_ids = []
        
        for object_id, trackable_obj in trackable_objects.items():
            if trackable_obj.is_stale(max_age_seconds):
                stale_ids.append(object_id)
        
        # Remove stale objects
        for object_id in stale_ids:
            del trackable_objects[object_id]
        
        if stale_ids:
            logger.info(f"Cleaned up {len(stale_ids)} stale objects: {stale_ids}")
        
        return stale_ids
    
    def reset_statistics(self):
        """Reset internal statistics."""
        logger.info("DemographicsTracker statistics reset")
    
    def get_configuration(self) -> dict:
        """
        Get current configuration.
        
        Returns:
            dict: Current configuration
        """
        return {
            'face_confidence_threshold': self.face_confidence_threshold,
            'gender_age_confidence_threshold': self.gender_age_confidence_threshold,
            'consensus_threshold': self.consensus_threshold,
            'update_interval': self.update_interval
        }
    
    def update_configuration(self, **kwargs):
        """
        Update configuration.
        
        Args:
            **kwargs: Configuration parameters to update
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
                logger.info(f"Updated {key} to {value}")
            else:
                logger.warning(f"Unknown configuration parameter: {key}")
