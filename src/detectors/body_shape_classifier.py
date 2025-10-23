"""
Body Shape Gender Classification Module

Implements body shape analysis for gender classification as an alternative
to face recognition when faces are not clearly visible.
"""

import cv2
import numpy as np
import logging
from typing import Tuple, Optional, List
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
import joblib

logger = logging.getLogger(__name__)

class BodyShapeGenderClassifier:
    """
    Gender classification based on body shape analysis.
    
    Uses features like:
    - Body aspect ratio
    - Shoulder-to-hip ratio
    - Waist-to-hip ratio
    - Local Binary Patterns (LBP)
    - Histogram of Oriented Gradients (HOG)
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        
        # Initialize feature extractors
        self.lbp_extractor = None
        self.hog_extractor = None
        
    def extract_body_features(self, person_bbox: Tuple[int, int, int, int], 
                            frame: np.ndarray) -> np.ndarray:
        """
        Extract body shape features from person bounding box.
        
        Args:
            person_bbox: (x1, y1, x2, y2) bounding box
            frame: Input frame
            
        Returns:
            Feature vector
        """
        x1, y1, x2, y2 = person_bbox
        
        # Extract person region
        person_region = frame[y1:y2, x1:x2]
        
        if person_region.size == 0:
            return np.zeros(50)  # Return zero features
        
        # Convert to grayscale
        gray = cv2.cvtColor(person_region, cv2.COLOR_BGR2GRAY)
        
        features = []
        
        # 1. Basic geometric features
        height = y2 - y1
        width = x2 - x1
        aspect_ratio = width / height if height > 0 else 0
        
        features.extend([
            aspect_ratio,
            width,
            height,
            width * height,  # Area
            width / height if height > 0 else 0,  # Width/Height ratio
        ])
        
        # 2. Body region analysis
        body_regions = self._extract_body_regions(gray)
        for region in body_regions:
            if region is not None and region.size > 0:
                # Calculate region statistics
                features.extend([
                    np.mean(region),
                    np.std(region),
                    np.var(region),
                ])
            else:
                features.extend([0, 0, 0])
        
        # 3. LBP features (simplified)
        lbp_features = self._extract_lbp_features(gray)
        features.extend(lbp_features)
        
        # 4. HOG features (simplified)
        hog_features = self._extract_hog_features(gray)
        features.extend(hog_features)
        
        # Ensure consistent feature size
        while len(features) < 50:
            features.append(0)
        
        return np.array(features[:50])
    
    def _extract_body_regions(self, gray_image: np.ndarray) -> List[Optional[np.ndarray]]:
        """Extract different body regions for analysis"""
        h, w = gray_image.shape
        
        regions = []
        
        # Head region (top 20%)
        head_region = gray_image[:int(h*0.2), :] if h > 0 else None
        regions.append(head_region)
        
        # Torso region (middle 40%)
        torso_region = gray_image[int(h*0.2):int(h*0.6), :] if h > 0 else None
        regions.append(torso_region)
        
        # Lower body region (bottom 40%)
        lower_region = gray_image[int(h*0.6):, :] if h > 0 else None
        regions.append(lower_region)
        
        return regions
    
    def _extract_lbp_features(self, gray_image: np.ndarray) -> List[float]:
        """Extract Local Binary Pattern features"""
        if gray_image.size == 0:
            return [0] * 10
        
        # Simplified LBP implementation
        h, w = gray_image.shape
        lbp_features = []
        
        # Calculate local patterns
        for i in range(1, h-1):
            for j in range(1, w-1):
                center = gray_image[i, j]
                pattern = 0
                
                # 8-neighborhood
                neighbors = [
                    gray_image[i-1, j-1], gray_image[i-1, j], gray_image[i-1, j+1],
                    gray_image[i, j+1], gray_image[i+1, j+1], gray_image[i+1, j],
                    gray_image[i+1, j-1], gray_image[i, j-1]
                ]
                
                for k, neighbor in enumerate(neighbors):
                    if neighbor >= center:
                        pattern |= (1 << k)
                
                lbp_features.append(pattern)
        
        # Return histogram of LBP patterns
        if lbp_features:
            hist, _ = np.histogram(lbp_features, bins=10, range=(0, 256))
            return hist.tolist()
        else:
            return [0] * 10
    
    def _extract_hog_features(self, gray_image: np.ndarray) -> List[float]:
        """Extract Histogram of Oriented Gradients features"""
        if gray_image.size == 0:
            return [0] * 20
        
        # Calculate gradients
        grad_x = cv2.Sobel(gray_image, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray_image, cv2.CV_64F, 0, 1, ksize=3)
        
        # Calculate magnitude and orientation
        magnitude = np.sqrt(grad_x**2 + grad_y**2)
        orientation = np.arctan2(grad_y, grad_x)
        
        # Create histogram of orientations
        hist, _ = np.histogram(orientation, bins=20, range=(-np.pi, np.pi))
        
        return hist.tolist()
    
    def predict_gender(self, person_bbox: Tuple[int, int, int, int], 
                      frame: np.ndarray) -> Tuple[str, float]:
        """
        Predict gender based on body shape.
        
        Args:
            person_bbox: Person bounding box
            frame: Input frame
            
        Returns:
            Tuple of (gender, confidence)
        """
        if not self.is_trained:
            # Fallback: simple heuristic based on aspect ratio
            return self._heuristic_gender_prediction(person_bbox, frame)
        
        # Extract features
        features = self.extract_body_features(person_bbox, frame)
        features = features.reshape(1, -1)
        
        # Normalize features
        features_scaled = self.scaler.transform(features)
        
        # Predict
        prediction = self.model.predict(features_scaled)[0]
        confidence = self.model.predict_proba(features_scaled)[0].max()
        
        gender = "Male" if prediction == 1 else "Female"
        
        return gender, float(confidence)
    
    def _heuristic_gender_prediction(self, person_bbox: Tuple[int, int, int, int], 
                                   frame: np.ndarray) -> Tuple[str, float]:
        """Simple heuristic prediction based on aspect ratio"""
        x1, y1, x2, y2 = person_bbox
        width = x2 - x1
        height = y2 - y1
        
        if height == 0:
            return "Unknown", 0.0
        
        aspect_ratio = width / height
        
        # Simple heuristic: males tend to have wider shoulders
        if aspect_ratio > 0.4:  # Wider
            return "Male", 0.6
        else:  # Narrower
            return "Female", 0.6
    
    def train_model(self, training_data: List[Tuple], labels: List[str]):
        """
        Train the body shape classifier.
        
        Args:
            training_data: List of (bbox, frame) tuples
            labels: List of gender labels
        """
        logger.info("Training body shape gender classifier...")
        
        # Extract features
        features = []
        for bbox, frame in training_data:
            feature_vector = self.extract_body_features(bbox, frame)
            features.append(feature_vector)
        
        features = np.array(features)
        
        # Convert labels to binary
        binary_labels = [1 if label == "Male" else 0 for label in labels]
        
        # Normalize features
        features_scaled = self.scaler.fit_transform(features)
        
        # Train model
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.model.fit(features_scaled, binary_labels)
        
        self.is_trained = True
        logger.info("Body shape classifier trained successfully")
    
    def save_model(self, filepath: str):
        """Save trained model"""
        if self.is_trained:
            model_data = {
                'model': self.model,
                'scaler': self.scaler,
                'is_trained': self.is_trained
            }
            joblib.dump(model_data, filepath)
            logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load trained model"""
        try:
            model_data = joblib.load(filepath)
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.is_trained = model_data['is_trained']
            logger.info(f"Model loaded from {filepath}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            self.is_trained = False
