"""
Gender & Age Detection Module

Implements the core detector for gender and age classification using
OpenCV DNN models from the Gender-and-Age-Detection repository.
"""

import cv2
import numpy as np
import logging
from typing import List, Optional, Tuple
from pathlib import Path
import time

from .constants import (
    AGE_LIST, GENDER_LIST, MODEL_MEAN_VALUES,
    FACE_CONFIDENCE_THRESHOLD, FACE_PADDING,
    FACE_DETECTION_SIZE, GENDER_AGE_INPUT_SIZE,
    FACE_PROTO, FACE_MODEL, AGE_PROTO, AGE_MODEL,
    GENDER_PROTO, GENDER_MODEL, ErrorCodes
)
from ..models.demographics import DemographicsResult, FaceDetection

logger = logging.getLogger(__name__)

class GenderAgeDetector:
    """
    Main detector class for gender and age classification.
    
    Uses three separate models:
    1. Face detection (OpenCV DNN)
    2. Gender classification (Caffe)
    3. Age classification (Caffe)
    """
    
    def __init__(self, model_dir: str = 'models/gender_ages_detection', 
                 face_conf_threshold: float = FACE_CONFIDENCE_THRESHOLD):
        """
        Initialize the detector.
        
        Args:
            model_dir: Directory containing model files
            face_conf_threshold: Confidence threshold for face detection
        """
        self.model_dir = model_dir
        self.face_conf_threshold = face_conf_threshold
        
        # Model networks
        self.face_net = None
        self.gender_net = None
        self.age_net = None
        
        # Model loading status
        self.models_loaded = False
        self.load_error = None
        
        # Statistics
        self.total_detections = 0
        self.successful_detections = 0
        
        logger.info(f"GenderAgeDetector initialized with model_dir: {model_dir}")
    
    def load_models(self) -> bool:
        """
        Load all required models.
        
        Returns:
            True if all models loaded successfully, False otherwise
        """
        try:
            logger.info("Loading demographics detection models...")
            
            # Load face detection model
            face_proto_path = Path(self.model_dir) / FACE_PROTO
            face_model_path = Path(self.model_dir) / FACE_MODEL
            
            if not face_proto_path.exists() or not face_model_path.exists():
                raise FileNotFoundError(f"Face detection model files not found in {self.model_dir}")
            
            self.face_net = cv2.dnn.readNetFromTensorflow(str(face_model_path), str(face_proto_path))
            logger.info("✓ Face detection model loaded")
            
            # Load gender classification model
            gender_proto_path = Path(self.model_dir) / GENDER_PROTO
            gender_model_path = Path(self.model_dir) / GENDER_MODEL
            
            if not gender_proto_path.exists() or not gender_model_path.exists():
                raise FileNotFoundError(f"Gender model files not found in {self.model_dir}")
            
            self.gender_net = cv2.dnn.readNetFromCaffe(str(gender_proto_path), str(gender_model_path))
            logger.info("✓ Gender classification model loaded")
            
            # Load age classification model
            age_proto_path = Path(self.model_dir) / AGE_PROTO
            age_model_path = Path(self.model_dir) / AGE_MODEL
            
            if not age_proto_path.exists() or not age_model_path.exists():
                raise FileNotFoundError(f"Age model files not found in {self.model_dir}")
            
            self.age_net = cv2.dnn.readNetFromCaffe(str(age_proto_path), str(age_model_path))
            logger.info("✓ Age classification model loaded")
            
            self.models_loaded = True
            self.load_error = None
            logger.info("All models loaded successfully!")
            return True
            
        except Exception as e:
            self.load_error = str(e)
            logger.error(f"Failed to load models: {e}")
            return False
    
    def detect_faces(self, frame: np.ndarray, person_bbox: Optional[Tuple[int, int, int, int]] = None) -> List[FaceDetection]:
        """
        Detect faces in the frame or within person bounding box.
        
        Args:
            frame: Input frame
            person_bbox: Optional person bounding box to limit search area
            
        Returns:
            List of detected faces
        """
        if not self.models_loaded:
            logger.error("Models not loaded. Call load_models() first.")
            return []
        
        try:
            # Extract ROI if person_bbox is provided
            if person_bbox is not None:
                x1, y1, x2, y2 = person_bbox
                roi = frame[y1:y2, x1:x2]
                roi_offset = (x1, y1)
            else:
                roi = frame
                roi_offset = (0, 0)
            
            # Create blob for face detection
            blob = cv2.dnn.blobFromImage(
                roi, 1.0, FACE_DETECTION_SIZE, 
                (104, 117, 123), swapRB=True, crop=False
            )
            
            # Run face detection
            self.face_net.setInput(blob)
            detections = self.face_net.forward()
            
            faces = []
            h, w = roi.shape[:2]
            
            # Process detections
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                
                if confidence > self.face_conf_threshold:
                    # Get bounding box coordinates
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    x1, y1, x2, y2 = box.astype("int")
                    
                    # Adjust coordinates to original frame
                    x1 += roi_offset[0]
                    y1 += roi_offset[1]
                    x2 += roi_offset[0]
                    y2 += roi_offset[1]
                    
                    # Add padding
                    x1 = max(0, x1 - FACE_PADDING)
                    y1 = max(0, y1 - FACE_PADDING)
                    x2 = min(frame.shape[1], x2 + FACE_PADDING)
                    y2 = min(frame.shape[0], y2 + FACE_PADDING)
                    
                    face = FaceDetection(
                        bbox=(x1, y1, x2, y2),
                        confidence=confidence
                    )
                    
                    # Validate face size
                    if face.is_valid_size():
                        faces.append(face)
            
            logger.debug(f"Detected {len(faces)} faces")
            return faces
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def predict_demographics(self, face_roi: np.ndarray) -> Optional[DemographicsResult]:
        """
        Predict gender and age for a face ROI.
        
        Args:
            face_roi: Face region of interest
            
        Returns:
            DemographicsResult or None if prediction fails
        """
        if not self.models_loaded:
            logger.error("Models not loaded. Call load_models() first.")
            return None
        
        try:
            # Resize face ROI to model input size
            face_resized = cv2.resize(face_roi, GENDER_AGE_INPUT_SIZE)
            
            # Create blob for gender prediction
            gender_blob = cv2.dnn.blobFromImage(
                face_resized, 1.0, GENDER_AGE_INPUT_SIZE,
                MODEL_MEAN_VALUES, swapRB=False
            )
            
            # Predict gender
            self.gender_net.setInput(gender_blob)
            gender_preds = self.gender_net.forward()
            gender_idx = np.argmax(gender_preds[0])
            gender_confidence = gender_preds[0][gender_idx]
            gender = GENDER_LIST[gender_idx]
            
            # Predict age
            self.age_net.setInput(gender_blob)
            age_preds = self.age_net.forward()
            age_idx = np.argmax(age_preds[0])
            age_confidence = age_preds[0][age_idx]
            age_range = AGE_LIST[age_idx]
            
            # Calculate overall detection quality
            detection_quality = (gender_confidence + age_confidence) / 2
            
            result = DemographicsResult(
                gender=gender,
                gender_confidence=float(gender_confidence),
                age_range=age_range,
                age_confidence=float(age_confidence),
                face_bbox=(0, 0, face_roi.shape[1], face_roi.shape[0]),  # Relative to face ROI
                detection_quality=float(detection_quality)
            )
            
            logger.debug(f"Predicted: {gender} ({gender_confidence:.2f}), {age_range} ({age_confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"Demographics prediction failed: {e}")
            return None
    
    def process_person(self, frame: np.ndarray, person_bbox: Tuple[int, int, int, int]) -> Optional[DemographicsResult]:
        """
        Process a person bounding box to detect demographics.
        
        Args:
            frame: Input frame
            person_bbox: Person bounding box (x1, y1, x2, y2)
            
        Returns:
            DemographicsResult or None if no face detected or prediction fails
        """
        start_time = time.time()
        
        try:
            # Detect faces in person bounding box
            faces = self.detect_faces(frame, person_bbox)
            
            if not faces:
                logger.debug("No faces detected in person bounding box")
                return None
            
            # Use the largest face (highest confidence)
            best_face = max(faces, key=lambda f: f.confidence)
            
            # Extract face ROI
            x1, y1, x2, y2 = best_face.bbox
            face_roi = frame[y1:y2, x1:x2]
            
            if face_roi.size == 0:
                logger.warning("Empty face ROI")
                return None
            
            # Predict demographics
            result = self.predict_demographics(face_roi)
            
            if result:
                # Update face bbox to absolute coordinates
                result.face_bbox = best_face.bbox
                
                # Update statistics
                self.total_detections += 1
                if result.is_valid():
                    self.successful_detections += 1
                
                detection_time = time.time() - start_time
                logger.debug(f"Demographics detection completed in {detection_time:.3f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Person processing failed: {e}")
            return None
    
    def process_frame(self, frame: np.ndarray, person_bboxes: List[Tuple[int, int, int, int]]) -> List[DemographicsResult]:
        """
        Process multiple person bounding boxes in a frame.
        
        Args:
            frame: Input frame
            person_bboxes: List of person bounding boxes
            
        Returns:
            List of DemographicsResult objects
        """
        results = []
        
        for bbox in person_bboxes:
            result = self.process_person(frame, bbox)
            if result:
                results.append(result)
        
        return results
    
    def get_statistics(self) -> dict:
        """Get detection statistics"""
        success_rate = self.successful_detections / self.total_detections if self.total_detections > 0 else 0
        
        return {
            'total_detections': self.total_detections,
            'successful_detections': self.successful_detections,
            'success_rate': success_rate,
            'models_loaded': self.models_loaded,
            'load_error': self.load_error
        }
    
    def reset_statistics(self) -> None:
        """Reset detection statistics"""
        self.total_detections = 0
        self.successful_detections = 0
    
    def is_ready(self) -> bool:
        """Check if detector is ready for use"""
        return self.models_loaded and self.load_error is None
