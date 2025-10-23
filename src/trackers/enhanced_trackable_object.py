# src/trackers/enhanced_trackable_object.py

import logging
import numpy as np
from typing import List, Optional, Tuple
from datetime import datetime
from src.models.demographics import DemographicsResult
from src.utils.geometric_utils import predict_bbox
from src.validators.demographics_validator import DemographicsValidator

logger = logging.getLogger(__name__)

class EnhancedTrackableObject:
    """
    Enhanced TrackableObject with demographics tracking capabilities.
    
    Extends the original TrackableObject to include:
    - Demographics history tracking
    - Consensus-based final demographics
    - Confidence scoring
    - Stable frame counting
    """
    
    def __init__(self, objectID: int, centroid: Tuple[int, int], bbox: Optional[Tuple[int, int, int, int]] = None):
        """
        Args:
            objectID: Unique ID
            centroid: Initial centroid (x, y)
            bbox: Initial bounding box (startX, startY, endX, endY) - OPTIONAL
        """
        # Original attributes
        self.objectID = objectID
        self.centroids = [centroid]
        self.counted = False
        self.direction = None
        self.first_seen = datetime.now()
        self.last_seen = datetime.now()
        
        # Enhanced demographics
        self.demographics_history: List[DemographicsResult] = []
        self.final_demographics: Optional[DemographicsResult] = None
        self.demographics_confidence = 0.0
        self.demographics_stable_frames = 0
        self.consensus_threshold = 5  # CHANGED: 2 → 5
        self.last_demographics_update = None
        self.demographics_update_interval = 30
        
        # NEW: Validator
        self.validator = DemographicsValidator()
        
        # NEW: Bbox tracking
        self.bbox_history: List[Tuple[int, int, int, int]] = []
        self.last_bbox: Optional[Tuple[int, int, int, int]] = bbox
        if bbox:
            self.bbox_history.append(bbox)
        
        # NEW: Frame tracking
        self.missed_frames: int = 0
        self.last_seen_frame: int = 0
        self.is_predicted: bool = False
    
    def add_demographics_prediction(self, demographics: DemographicsResult) -> bool:
        """Add with validation"""
        # FIX: Add confidence filtering
        if not self.validator.validate_confidence(demographics, 0.8, 0.8):
            logger.debug(f"Rejected low conf for ID {self.objectID}")
            return False
        
        # FIX: Add temporal consistency check
        if not self.validator.validate_gender_consistency(
            self.demographics_history, demographics, threshold=0.7
        ):
            return False
        
        self.demographics_history.append(demographics)
        self.last_demographics_update = datetime.now()
        
        if len(self.demographics_history) > 20:
            self.demographics_history = self.demographics_history[-20:]
        
        if len(self.demographics_history) >= self.consensus_threshold:
            return self._update_final_demographics()
        
        return False
    
    def _update_final_demographics(self) -> bool:
        """Weighted consensus with ratio check"""
        if len(self.demographics_history) < self.consensus_threshold:
            return False
        
        window_size = min(10, len(self.demographics_history))
        recent = self.demographics_history[-window_size:]
        
        # Weighted voting
        gender_votes = {}
        age_votes = {}
        gender_confidences = []
        age_confidences = []
        
        for pred in recent:
            if pred.gender:
                weight = pred.gender_confidence
                gender_votes[pred.gender] = gender_votes.get(pred.gender, 0) + weight
                gender_confidences.append(pred.gender_confidence)
            if pred.age_range:
                weight = pred.age_confidence
                age_votes[pred.age_range] = age_votes.get(pred.age_range, 0) + weight
                age_confidences.append(pred.age_confidence)
        
        # FIX: Check consensus ratio
        if gender_votes:
            total_weight = sum(gender_votes.values())
            max_weight = max(gender_votes.values())
            consensus_ratio = max_weight / total_weight
            
            if consensus_ratio < 0.7:  # 70% agreement required
                return False
        
        # Determine final values
        final_gender = max(gender_votes, key=gender_votes.get) if gender_votes else None
        final_age = max(age_votes, key=age_votes.get) if age_votes else None
        gender_confidence = np.mean(gender_confidences) if gender_confidences else 0.0
        age_confidence = np.mean(age_confidences) if age_confidences else 0.0
        
        new_final = DemographicsResult(
            gender=final_gender,
            age_range=final_age,
            gender_confidence=gender_confidence,
            age_confidence=age_confidence,
            face_bbox=(0, 0, 0, 0),
            detection_quality=float((gender_confidence + age_confidence) / 2.0)
        )
        
        demographics_changed = (
            self.final_demographics is None or
            self.final_demographics.gender != final_gender or
            self.final_demographics.age_range != final_age
        )
        
        if demographics_changed:
            self.final_demographics = new_final
            self.demographics_confidence = (gender_confidence + age_confidence) / 2
            self.demographics_stable_frames = 0
            return True
        else:
            self.demographics_stable_frames += 1
            return False
    
    def should_update_demographics(self, frame_count: int) -> bool:
        """
        Check if demographics should be updated for this frame.
        
        Args:
            frame_count: Current frame number
            
        Returns:
            bool: True if demographics should be updated
        """
        # Always update for first few frames to establish demographics
        if frame_count <= 5:
            return True
        
        # Update every 10 frames for better responsiveness
        return frame_count % 10 == 0
    
    def get_demographics_summary(self) -> dict:
        """
        Get a summary of demographics information.
        
        Returns:
            dict: Demographics summary
        """
        if not self.final_demographics:
            return {
                'gender': 'Unknown',
                'age': 'Unknown',
                'confidence': 0.0,
                'stable_frames': self.demographics_stable_frames,
                'total_predictions': len(self.demographics_history)
            }
        
        return {
            'gender': self.final_demographics.gender or 'Unknown',
            'age': self.final_demographics.age or 'Unknown',
            'confidence': self.demographics_confidence,
            'stable_frames': self.demographics_stable_frames,
            'total_predictions': len(self.demographics_history)
        }
    
    def update_centroid(self, centroid: Tuple[int, int]):
        """
        Update the centroid and last seen time.
        
        Args:
            centroid: New centroid position (x, y)
        """
        self.centroids.append(centroid)
        self.last_seen = datetime.now()
        
        # Keep only recent centroids (last 50)
        if len(self.centroids) > 50:
            self.centroids = self.centroids[-50:]

    def update_with_bbox(self, centroid: Tuple, bbox: Tuple, frame_number: int):
        """Update with detected bbox"""
        self.centroids.append(centroid)
        self.last_bbox = bbox
        self.bbox_history.append(bbox)
        self.missed_frames = 0
        self.last_seen_frame = frame_number
        self.is_predicted = False
        self.last_seen = datetime.now()
        
        if len(self.bbox_history) > 50:
            self.bbox_history = self.bbox_history[-50:]
        if len(self.centroids) > 50:
            self.centroids = self.centroids[-50:]

    def update_predicted(self, frame_number: int):
        """Update with predicted position (no detection)"""
        predicted_bbox = predict_bbox(self.bbox_history)
        if predicted_bbox:
            self.last_bbox = predicted_bbox
            predicted_centroid = (
                (predicted_bbox[0] + predicted_bbox[2]) // 2,
                (predicted_bbox[1] + predicted_bbox[3]) // 2
            )
            self.centroids.append(predicted_centroid)
        
        self.missed_frames += 1
        self.last_seen_frame = frame_number
        self.is_predicted = True

    def should_deregister(self, max_missed: int = 30) -> bool:
        """Check if should remove object"""
        return self.missed_frames > max_missed
    
    def get_direction(self) -> Optional[str]:
        """
        Calculate direction based on centroid movement.
        
        Returns:
            Optional[str]: 'up', 'down', or None
        """
        if len(self.centroids) < 2:
            return None
        
        # Calculate direction from recent centroids
        recent_centroids = self.centroids[-10:]  # Last 10 centroids
        if len(recent_centroids) < 2:
            return None
        
        # Calculate average y movement
        y_coords = [c[1] for c in recent_centroids]
        y_movement = np.mean(np.diff(y_coords))
        
        if y_movement < -5:  # Moving up
            return 'up'
        elif y_movement > 5:  # Moving down
            return 'down'
        else:
            return None
    
    def is_stale(self, max_age_seconds: int = 60) -> bool:
        """
        Check if the object is stale (not updated recently).
        
        Args:
            max_age_seconds: Maximum age in seconds
            
        Returns:
            bool: True if object is stale
        """
        age = (datetime.now() - self.last_seen).total_seconds()
        return age > max_age_seconds
    
    def __str__(self) -> str:
        """String representation of the object."""
        demographics = self.get_demographics_summary()
        return (f"EnhancedTrackableObject(ID={self.objectID}, "
                f"centroids={len(self.centroids)}, "
                f"counted={self.counted}, "
                f"gender={demographics['gender']}, "
                f"age={demographics['age']}, "
                f"confidence={demographics['confidence']:.2f})")
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return self.__str__()
