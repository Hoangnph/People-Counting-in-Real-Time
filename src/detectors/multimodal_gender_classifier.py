"""
Multi-Modal Gender Classification Module

Combines face recognition and body shape analysis for robust gender classification.
"""

import cv2
import numpy as np
import logging
from typing import Tuple, Optional, List
from src.detectors.enhanced_face_detector import EnhancedFaceDetector
from src.detectors.body_shape_classifier import BodyShapeGenderClassifier
from src.models.demographics import DemographicsResult

logger = logging.getLogger(__name__)

class MultiModalGenderClassifier:
    """
    Multi-modal gender classifier combining face and body shape analysis.
    
    Strategy:
    1. Try face-based detection first (high confidence)
    2. Fallback to body shape analysis if face fails
    3. Combine results with weighted voting
    """
    
    def __init__(self, model_dir: str = 'models/gender_ages_detection'):
        self.face_detector = EnhancedFaceDetector(model_dir, face_conf_threshold=0.1)
        self.body_classifier = BodyShapeGenderClassifier()
        
        # Weights for different methods
        self.face_weight = 0.7
        self.body_weight = 0.3
        
        # Confidence thresholds
        self.min_face_confidence = 0.3
        self.min_body_confidence = 0.5
        
    def predict_demographics(self, person_bbox: Tuple[int, int, int, int], 
                           frame: np.ndarray) -> Optional[DemographicsResult]:
        """
        Predict demographics using multi-modal approach.
        
        Args:
            person_bbox: Person bounding box (x1, y1, x2, y2)
            frame: Input frame
            
        Returns:
            DemographicsResult or None
        """
        predictions = []
        confidences = []
        
        # Method 1: Face-based detection
        face_prediction = self._predict_from_face(person_bbox, frame)
        if face_prediction:
            predictions.append(face_prediction)
            confidences.append(face_prediction.detection_quality)
            logger.debug(f"Face prediction: {face_prediction.gender} (conf: {face_prediction.detection_quality:.2f})")
        
        # Method 2: Body shape analysis
        body_prediction = self._predict_from_body(person_bbox, frame)
        if body_prediction:
            predictions.append(body_prediction)
            confidences.append(body_prediction.detection_quality)
            logger.debug(f"Body prediction: {body_prediction.gender} (conf: {body_prediction.detection_quality:.2f})")
        
        # Combine predictions
        if not predictions:
            return None
        
        return self._combine_predictions(predictions, confidences)
    
    def _predict_from_face(self, person_bbox: Tuple[int, int, int, int], 
                          frame: np.ndarray) -> Optional[DemographicsResult]:
        """Predict demographics from face detection"""
        try:
            # Detect faces in person region
            faces = self.face_detector.detect_faces(frame, person_bbox)
            
            if len(faces) == 0:
                return None
            
            # Use largest face
            largest_face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
            face_bbox = largest_face.bbox
            
            # Extract face ROI
            x1, y1, x2, y2 = face_bbox
            face_roi = frame[y1:y2, x1:x2]
            
            if face_roi.shape[0] == 0 or face_roi.shape[1] == 0:
                return None
            
            # Predict demographics
            demographics = self.face_detector.predict_demographics(face_roi)
            
            if demographics and demographics.detection_quality >= self.min_face_confidence:
                demographics.face_bbox = face_bbox
                return demographics
            
            return None
            
        except Exception as e:
            logger.warning(f"Face prediction failed: {e}")
            return None
    
    def _predict_from_body(self, person_bbox: Tuple[int, int, int, int], 
                          frame: np.ndarray) -> Optional[DemographicsResult]:
        """Predict demographics from body shape"""
        try:
            gender, confidence = self.body_classifier.predict_gender(person_bbox, frame)
            
            if confidence >= self.min_body_confidence:
                return DemographicsResult(
                    gender=gender,
                    age_range="Unknown",  # Body shape doesn't provide age
                    gender_confidence=confidence,
                    age_confidence=0.0,
                    face_bbox=(0, 0, 0, 0),  # No face bbox for body prediction
                    detection_quality=confidence
                )
            
            return None
            
        except Exception as e:
            logger.warning(f"Body prediction failed: {e}")
            return None
    
    def _combine_predictions(self, predictions: List[DemographicsResult], 
                           confidences: List[float]) -> DemographicsResult:
        """Combine multiple predictions with weighted voting"""
        if len(predictions) == 1:
            return predictions[0]
        
        # Weighted voting for gender
        gender_votes = {}
        total_weight = 0
        
        for i, pred in enumerate(predictions):
            weight = confidences[i]
            total_weight += weight
            
            if pred.gender in gender_votes:
                gender_votes[pred.gender] += weight
            else:
                gender_votes[pred.gender] = weight
        
        # Determine final gender
        final_gender = max(gender_votes, key=gender_votes.get) if gender_votes else "Unknown"
        gender_confidence = gender_votes[final_gender] / total_weight if total_weight > 0 else 0
        
        # For age, prefer face-based prediction
        final_age = "Unknown"
        age_confidence = 0.0
        
        for pred in predictions:
            if pred.age_range != "Unknown" and pred.age_confidence > age_confidence:
                final_age = pred.age_range
                age_confidence = pred.age_confidence
        
        # Calculate overall confidence
        overall_confidence = (gender_confidence + age_confidence) / 2
        
        return DemographicsResult(
            gender=final_gender,
            age_range=final_age,
            gender_confidence=gender_confidence,
            age_confidence=age_confidence,
            face_bbox=predictions[0].face_bbox,  # Use first prediction's face bbox
            detection_quality=overall_confidence
        )
    
    def set_weights(self, face_weight: float, body_weight: float):
        """Set weights for different prediction methods"""
        self.face_weight = face_weight
        self.body_weight = body_weight
        
        # Normalize weights
        total = face_weight + body_weight
        if total > 0:
            self.face_weight /= total
            self.body_weight /= total
    
    def set_confidence_thresholds(self, face_threshold: float, body_threshold: float):
        """Set confidence thresholds for different methods"""
        self.min_face_confidence = face_threshold
        self.min_body_confidence = body_threshold
