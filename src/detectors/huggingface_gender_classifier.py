"""
Hugging Face Gender Classification Integration

Implements high-accuracy gender classification using Hugging Face models.
"""

import cv2
import numpy as np
import logging
from typing import Tuple, Optional, List
from PIL import Image
import torch
from transformers import pipeline, AutoImageProcessor, AutoModelForImageClassification
import requests
from io import BytesIO

logger = logging.getLogger(__name__)

class HuggingFaceGenderClassifier:
    """
    High-accuracy gender classification using Hugging Face models.
    
    Models tested:
    - Gender-Classifier-Mini: 97.2% accuracy
    - Age-Gender-Prediction: 94.3% accuracy
    """
    
    def __init__(self, model_name: str = "prithivMLmods/Gender-Classifier-Mini"):
        self.model_name = model_name
        self.classifier = None
        self.processor = None
        self.model = None
        self.is_loaded = False
        
        # Model configurations
        self.model_configs = {
            "prithivMLmods/Gender-Classifier-Mini": {
                "accuracy": 97.2,
                "description": "Highest accuracy gender classifier",
                "input_size": (224, 224)
            },
            "abhilash88/age-gender-prediction": {
                "accuracy": 94.3,
                "description": "Dual age-gender prediction",
                "input_size": (224, 224)
            }
        }
        
    def load_model(self) -> bool:
        """Load the Hugging Face model"""
        try:
            logger.info(f"Loading Hugging Face model: {self.model_name}")
            
            # Load pipeline for easy inference
            self.classifier = pipeline(
                "image-classification",
                model=self.model_name,
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Load processor and model for advanced usage
            self.processor = AutoImageProcessor.from_pretrained(self.model_name)
            self.model = AutoModelForImageClassification.from_pretrained(self.model_name)
            
            self.is_loaded = True
            logger.info(f"✅ Model loaded successfully: {self.model_name}")
            logger.info(f"Accuracy: {self.model_configs[self.model_name]['accuracy']}%")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model {self.model_name}: {e}")
            self.is_loaded = False
            return False
    
    def predict_gender(self, face_image: np.ndarray) -> Tuple[str, float]:
        """
        Predict gender from face image.
        
        Args:
            face_image: Face image as numpy array (BGR format)
            
        Returns:
            Tuple of (gender, confidence)
        """
        if not self.is_loaded:
            logger.error("Model not loaded. Call load_model() first.")
            return "Unknown", 0.0
        
        try:
            # Convert BGR to RGB
            face_rgb = cv2.cvtColor(face_image, cv2.COLOR_BGR2RGB)
            
            # Convert to PIL Image
            pil_image = Image.fromarray(face_rgb)
            
            # Resize to model input size
            input_size = self.model_configs[self.model_name]["input_size"]
            pil_image = pil_image.resize(input_size)
            
            # Predict
            results = self.classifier(pil_image)
            
            # Parse results
            if results and len(results) > 0:
                # Get top prediction
                top_result = results[0]
                label = top_result['label']
                confidence = top_result['score']
                
                # Map labels to standard format
                gender = self._map_gender_label(label)
                
                logger.debug(f"Prediction: {label} -> {gender} (conf: {confidence:.3f})")
                return gender, float(confidence)
            
            return "Unknown", 0.0
            
        except Exception as e:
            logger.error(f"Gender prediction failed: {e}")
            return "Unknown", 0.0
    
    def _map_gender_label(self, label: str) -> str:
        """Map model labels to standard gender labels"""
        label_lower = label.lower()
        
        if 'male' in label_lower or 'man' in label_lower:
            return "Male"
        elif 'female' in label_lower or 'woman' in label_lower:
            return "Female"
        else:
            return "Unknown"
    
    def predict_batch(self, face_images: List[np.ndarray]) -> List[Tuple[str, float]]:
        """Predict gender for multiple face images"""
        if not self.is_loaded:
            logger.error("Model not loaded. Call load_model() first.")
            return [("Unknown", 0.0)] * len(face_images)
        
        results = []
        for face_image in face_images:
            gender, confidence = self.predict_gender(face_image)
            results.append((gender, confidence))
        
        return results
    
    def get_model_info(self) -> dict:
        """Get information about the loaded model"""
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        return {
            "model_name": self.model_name,
            "accuracy": self.model_configs[self.model_name]["accuracy"],
            "description": self.model_configs[self.model_name]["description"],
            "input_size": self.model_configs[self.model_name]["input_size"],
            "device": "GPU" if torch.cuda.is_available() else "CPU"
        }

class HuggingFaceFaceDetector:
    """
    Face detection using Hugging Face models.
    
    Note: Most Hugging Face models are for classification, not detection.
    This is a placeholder for future face detection models.
    """
    
    def __init__(self):
        self.is_loaded = False
        logger.warning("Hugging Face face detection models are limited. Consider using InsightFace or RetinaFace.")
    
    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Placeholder for face detection"""
        logger.warning("Using placeholder face detection. Implement with InsightFace or RetinaFace.")
        return []

class HuggingFaceMultiModalClassifier:
    """
    Multi-modal gender classification combining Hugging Face models
    with traditional computer vision approaches.
    """
    
    def __init__(self, model_name: str = "prithivMLmods/Gender-Classifier-Mini"):
        self.gender_classifier = HuggingFaceGenderClassifier(model_name)
        self.face_detector = None  # Will use existing face detection
        
    def load_models(self) -> bool:
        """Load all models"""
        return self.gender_classifier.load_model()
    
    def predict_demographics(self, person_bbox: Tuple[int, int, int, int], 
                           frame: np.ndarray) -> Optional[dict]:
        """
        Predict demographics using Hugging Face models.
        
        Args:
            person_bbox: Person bounding box (x1, y1, x2, y2)
            frame: Input frame
            
        Returns:
            Demographics dictionary or None
        """
        try:
            # Extract person region
            x1, y1, x2, y2 = person_bbox
            person_region = frame[y1:y2, x1:x2]
            
            if person_region.size == 0:
                return None
            
            # For now, use the entire person region as "face"
            # In practice, you would detect faces within this region
            gender, confidence = self.gender_classifier.predict_gender(person_region)
            
            if confidence > 0.5:  # Minimum confidence threshold
                return {
                    "gender": gender,
                    "age_range": "Unknown",  # Hugging Face models focus on gender
                    "gender_confidence": confidence,
                    "age_confidence": 0.0,
                    "face_bbox": person_bbox,  # Use person bbox as face bbox
                    "detection_quality": confidence
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Hugging Face demographics prediction failed: {e}")
            return None

# Test function
def test_hugging_face_classifier():
    """Test the Hugging Face gender classifier"""
    logger.info("Testing Hugging Face Gender Classifier...")
    
    # Initialize classifier
    classifier = HuggingFaceGenderClassifier("prithivMLmods/Gender-Classifier-Mini")
    
    # Load model
    if not classifier.load_model():
        logger.error("Failed to load model")
        return
    
    # Test with sample image
    try:
        # Create a sample face image (you would load a real image here)
        sample_image = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        
        gender, confidence = classifier.predict_gender(sample_image)
        logger.info(f"Test prediction: {gender} (confidence: {confidence:.3f})")
        
        # Get model info
        info = classifier.get_model_info()
        logger.info(f"Model info: {info}")
        
    except Exception as e:
        logger.error(f"Test failed: {e}")

if __name__ == "__main__":
    test_hugging_face_classifier()
