"""
Enhanced Face Detection Module - Emergency Fix

Implements multiple face detection strategies for better reliability.
"""

import cv2
import numpy as np
import logging
from typing import List, Optional, Tuple
from pathlib import Path

from .constants import (
    AGE_LIST, GENDER_LIST, MODEL_MEAN_VALUES,
    FACE_CONFIDENCE_THRESHOLD, FACE_PADDING,
    FACE_DETECTION_SIZE, GENDER_AGE_INPUT_SIZE,
    FACE_PROTO, FACE_MODEL, AGE_PROTO, AGE_MODEL,
    GENDER_PROTO, GENDER_MODEL, ErrorCodes
)
from ..models.demographics import DemographicsResult, FaceDetection

logger = logging.getLogger(__name__)

class EnhancedFaceDetector:
    """
    Enhanced face detector with multiple fallback strategies.
    """
    
    def __init__(self, model_dir: str = 'models/gender_ages_detection', 
                 face_conf_threshold: float = 0.1):  # Emergency: lowered threshold
        """
        Initialize the enhanced detector.
        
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
        self.models_loaded = False
        
        # Load models
        self.load_models()
    
    def load_models(self):
        """Load all required models"""
        try:
            # Face detection model
            face_proto_path = Path(self.model_dir) / FACE_PROTO
            face_model_path = Path(self.model_dir) / FACE_MODEL
            
            if not face_proto_path.exists() or not face_model_path.exists():
                logger.error(f"Face detection model files not found in {self.model_dir}")
                return False
            
            self.face_net = cv2.dnn.readNetFromTensorflow(str(face_model_path), str(face_proto_path))
            logger.info("✓ Face detection model loaded")
            
            # Gender classification model
            gender_proto_path = Path(self.model_dir) / GENDER_PROTO
            gender_model_path = Path(self.model_dir) / GENDER_MODEL
            
            if not gender_proto_path.exists() or not gender_model_path.exists():
                logger.error(f"Gender model files not found in {self.model_dir}")
                return False
            
            self.gender_net = cv2.dnn.readNetFromCaffe(str(gender_proto_path), str(gender_model_path))
            logger.info("✓ Gender classification model loaded")
            
            # Age classification model
            age_proto_path = Path(self.model_dir) / AGE_PROTO
            age_model_path = Path(self.model_dir) / AGE_MODEL
            
            if not age_proto_path.exists() or not age_model_path.exists():
                logger.error(f"Age model files not found in {self.model_dir}")
                return False
            
            self.age_net = cv2.dnn.readNetFromCaffe(str(age_proto_path), str(age_model_path))
            logger.info("✓ Age classification model loaded")
            
            self.models_loaded = True
            logger.info("All models loaded successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            return False
    
    def detect_faces(self, frame: np.ndarray, person_bbox: Optional[Tuple[int, int, int, int]] = None) -> List[FaceDetection]:
        """
        Detect faces using multiple strategies for better reliability.
        
        Args:
            frame: Input frame
            person_bbox: Optional person bounding box to limit search area
            
        Returns:
            List of detected faces
        """
        if not self.models_loaded:
            logger.error("Models not loaded. Call load_models() first.")
            return []
        
        faces = []
        
        # Strategy 1: OpenCV DNN Face Detection (Primary)
        try:
            faces_dnn = self._detect_faces_dnn(frame, person_bbox)
            faces.extend(faces_dnn)
            logger.debug(f"DNN detected {len(faces_dnn)} faces")
        except Exception as e:
            logger.warning(f"DNN face detection failed: {e}")
        
        # Strategy 2: Haar Cascade Fallback (if DNN fails)
        if len(faces) == 0:
            try:
                faces_haar = self._detect_faces_haar(frame, person_bbox)
                faces.extend(faces_haar)
                logger.debug(f"Haar detected {len(faces_haar)} faces")
            except Exception as e:
                logger.warning(f"Haar face detection failed: {e}")
        
        # Strategy 3: Manual Face Region (if both fail)
        if len(faces) == 0 and person_bbox is not None:
            try:
                faces_manual = self._detect_faces_manual(frame, person_bbox)
                faces.extend(faces_manual)
                logger.debug(f"Manual detected {len(faces_manual)} faces")
            except Exception as e:
                logger.warning(f"Manual face detection failed: {e}")
        
        return faces

    def _detect_faces_dnn(self, frame: np.ndarray, person_bbox: Optional[Tuple[int, int, int, int]] = None) -> List[FaceDetection]:
        """DNN-based face detection with emergency low threshold"""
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
        
        # Emergency: Use very low threshold
        emergency_threshold = 0.1
        
        # Process detections
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            
            if confidence > emergency_threshold:
                # Get bounding box coordinates
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                x1, y1, x2, y2 = box.astype("int")
                
                # Adjust coordinates to original frame
                x1 += roi_offset[0]
                y1 += roi_offset[1]
                x2 += roi_offset[0]
                y2 += roi_offset[1]
                
                # Ensure coordinates are within frame bounds
                x1 = max(0, x1)
                y1 = max(0, y1)
                x2 = min(frame.shape[1], x2)
                y2 = min(frame.shape[0], y2)
                
                # Create face detection object
                face_detection = FaceDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=float(confidence)
                )
                faces.append(face_detection)
        
        return faces

    def _detect_faces_haar(self, frame: np.ndarray, person_bbox: Optional[Tuple[int, int, int, int]] = None) -> List[FaceDetection]:
        """Haar Cascade fallback face detection"""
        # Load Haar Cascade
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        
        if face_cascade.empty():
            logger.warning("Haar Cascade not loaded")
            return []
        
        # Extract ROI if person_bbox is provided
        if person_bbox is not None:
            x1, y1, x2, y2 = person_bbox
            roi = frame[y1:y2, x1:x2]
            roi_offset = (x1, y1)
        else:
            roi = frame
            roi_offset = (0, 0)
        
        # Convert to grayscale
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        
        # Detect faces with relaxed parameters
        faces_rect = face_cascade.detectMultiScale(gray, 1.1, 3)  # Reduced minNeighbors
        
        faces = []
        for (fx, fy, fw, fh) in faces_rect:
            # Adjust coordinates to original frame
            x1 = fx + roi_offset[0]
            y1 = fy + roi_offset[1]
            x2 = x1 + fw
            y2 = y1 + fh
            
            # Create face detection object
            face_detection = FaceDetection(
                bbox=(x1, y1, x2, y2),
                confidence=0.8  # Default confidence for Haar
            )
            faces.append(face_detection)
        
        return faces

    def _detect_faces_manual(self, frame: np.ndarray, person_bbox: Tuple[int, int, int, int]) -> List[FaceDetection]:
        """Manual face region detection as last resort"""
        x1, y1, x2, y2 = person_bbox
        h, w = frame.shape[:2]
        
        # Estimate face region in upper part of person bbox
        person_height = y2 - y1
        face_height = int(person_height * 0.3)  # Face is ~30% of person height
        face_width = int(face_height * 0.8)  # Face aspect ratio
        
        # Center face in person bbox
        face_x = x1 + (x2 - x1 - face_width) // 2
        face_y = y1 + int(person_height * 0.1)  # Face starts 10% from top
        
        # Ensure coordinates are within frame bounds
        face_x = max(0, face_x)
        face_y = max(0, face_y)
        face_x2 = min(w, face_x + face_width)
        face_y2 = min(h, face_y + face_height)
        
        # Create face detection object
        face_detection = FaceDetection(
            bbox=(face_x, face_y, face_x2, face_y2),
            confidence=0.5  # Low confidence for manual detection
        )
        
        return [face_detection]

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
            gender_confidence = float(gender_preds[0][gender_idx])
            
            # Create blob for age prediction
            age_blob = cv2.dnn.blobFromImage(
                face_resized, 1.0, GENDER_AGE_INPUT_SIZE,
                MODEL_MEAN_VALUES, swapRB=False
            )
            
            # Predict age
            self.age_net.setInput(age_blob)
            age_preds = self.age_net.forward()
            age_idx = np.argmax(age_preds[0])
            age_confidence = float(age_preds[0][age_idx])
            
            # Get labels
            predicted_gender = GENDER_LIST[gender_idx]
            predicted_age = AGE_LIST[age_idx]
            
            # Emergency: Lower confidence thresholds
            min_confidence = 0.3  # Lowered from 0.5
            
            if gender_confidence > min_confidence and age_confidence > min_confidence:
                return DemographicsResult(
                    gender=predicted_gender,
                    age_range=predicted_age,
                    gender_confidence=gender_confidence,
                    age_confidence=age_confidence,
                    face_bbox=(0, 0, 0, 0),  # Placeholder
                    detection_quality=float((gender_confidence + age_confidence) / 2.0)
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Demographics prediction failed: {e}")
            return None
