"""
Data Models for Demographics Detection

Contains data classes and structures used for storing and processing
demographics detection results.
"""

from dataclasses import dataclass, field
from typing import Tuple, Optional, List, Dict, Any
from datetime import datetime
import json

@dataclass
class DemographicsResult:
    """Represents a demographics detection result"""
    
    gender: str
    gender_confidence: float
    age_range: str
    age_confidence: float
    face_bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    detection_quality: float
    timestamp: datetime = field(default_factory=datetime.now)
    
    def is_valid(self) -> bool:
        """Check if the result meets quality thresholds"""
        from .constants import MIN_GENDER_CONFIDENCE, MIN_AGE_CONFIDENCE, MIN_DETECTION_QUALITY
        
        return (
            self.gender_confidence >= MIN_GENDER_CONFIDENCE and
            self.age_confidence >= MIN_AGE_CONFIDENCE and
            self.detection_quality >= MIN_DETECTION_QUALITY and
            self.gender in ['Male', 'Female'] and
            self.age_range in ['(0-2)', '(4-6)', '(8-12)', '(15-20)', 
                              '(25-32)', '(38-43)', '(48-53)', '(60-100)']
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'gender': self.gender,
            'gender_confidence': self.gender_confidence,
            'age_range': self.age_range,
            'age_confidence': self.age_confidence,
            'face_bbox': self.face_bbox,
            'detection_quality': self.detection_quality,
            'timestamp': self.timestamp.isoformat()
        }
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DemographicsResult':
        """Create from dictionary"""
        # Parse timestamp if it's a string
        if isinstance(data.get('timestamp'), str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        
        return cls(**data)
    
    def __str__(self) -> str:
        return (f"DemographicsResult(gender={self.gender}, "
                f"age={self.age_range}, "
                f"quality={self.detection_quality:.2f})")

@dataclass
class FaceDetection:
    """Represents a detected face"""
    
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float
    face_roi: Optional[Any] = None  # OpenCV image array
    
    @property
    def center(self) -> Tuple[int, int]:
        """Get center point of face"""
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)
    
    @property
    def area(self) -> int:
        """Get area of face bounding box"""
        x1, y1, x2, y2 = self.bbox
        return (x2 - x1) * (y2 - y1)
    
    @property
    def width(self) -> int:
        """Get width of face"""
        x1, _, x2, _ = self.bbox
        return x2 - x1
    
    @property
    def height(self) -> int:
        """Get height of face"""
        _, y1, _, y2 = self.bbox
        return y2 - y1
    
    def is_valid_size(self) -> bool:
        """Check if face size is within acceptable range"""
        from .constants import MIN_FACE_SIZE, MAX_FACE_SIZE
        
        width, height = self.width, self.height
        min_w, min_h = MIN_FACE_SIZE
        max_w, max_h = MAX_FACE_SIZE
        
        return (min_w <= width <= max_w and min_h <= height <= max_h)
    
    def __str__(self) -> str:
        return f"FaceDetection(bbox={self.bbox}, conf={self.confidence:.2f})"

@dataclass
class DemographicsHistory:
    """Manages demographics history for a tracked object"""
    
    results: List[DemographicsResult] = field(default_factory=list)
    max_history_size: int = 10
    
    def add_result(self, result: DemographicsResult) -> None:
        """Add a new result to history"""
        self.results.append(result)
        
        # Keep only recent results
        if len(self.results) > self.max_history_size:
            self.results = self.results[-self.max_history_size:]
    
    def get_best_result(self, strategy: str = 'highest_confidence') -> Optional[DemographicsResult]:
        """Get the best result based on strategy"""
        if not self.results:
            return None
        
        if strategy == 'highest_confidence':
            return max(self.results, key=lambda r: r.detection_quality)
        elif strategy == 'most_recent':
            return self.results[-1]
        elif strategy == 'majority_vote':
            return self._get_majority_vote_result()
        else:
            return self.results[-1]  # Default to most recent
    
    def _get_majority_vote_result(self) -> Optional[DemographicsResult]:
        """Get result based on majority vote"""
        if not self.results:
            return None
        
        # Count gender votes
        gender_votes = {}
        age_votes = {}
        
        for result in self.results:
            gender_votes[result.gender] = gender_votes.get(result.gender, 0) + 1
            age_votes[result.age_range] = age_votes.get(result.age_range, 0) + 1
        
        # Get most common gender and age
        most_common_gender = max(gender_votes, key=gender_votes.get)
        most_common_age = max(age_votes, key=age_votes.get)
        
        # Find result with both most common gender and age
        for result in reversed(self.results):  # Start from most recent
            if result.gender == most_common_gender and result.age_range == most_common_age:
                return result
        
        # Fallback to most recent
        return self.results[-1]
    
    def get_consensus_confidence(self) -> float:
        """Get average confidence across all results"""
        if not self.results:
            return 0.0
        
        return sum(r.detection_quality for r in self.results) / len(self.results)
    
    def clear(self) -> None:
        """Clear all results"""
        self.results.clear()
    
    def __len__(self) -> int:
        return len(self.results)

@dataclass
class DemographicsStats:
    """Statistics for demographics detection"""
    
    total_detections: int = 0
    successful_detections: int = 0
    gender_distribution: Dict[str, int] = field(default_factory=dict)
    age_distribution: Dict[str, int] = field(default_factory=dict)
    average_confidence: float = 0.0
    detection_times: List[float] = field(default_factory=list)
    
    def add_detection(self, result: DemographicsResult, detection_time: float) -> None:
        """Add a detection result"""
        self.total_detections += 1
        
        if result.is_valid():
            self.successful_detections += 1
            
            # Update distributions
            self.gender_distribution[result.gender] = self.gender_distribution.get(result.gender, 0) + 1
            self.age_distribution[result.age_range] = self.age_distribution.get(result.age_range, 0) + 1
            
            # Update average confidence
            total_confidence = self.average_confidence * (self.successful_detections - 1) + result.detection_quality
            self.average_confidence = total_confidence / self.successful_detections
        
        # Track detection time
        self.detection_times.append(detection_time)
        
        # Keep only recent detection times (last 100)
        if len(self.detection_times) > 100:
            self.detection_times = self.detection_times[-100:]
    
    def get_success_rate(self) -> float:
        """Get success rate of detections"""
        if self.total_detections == 0:
            return 0.0
        return self.successful_detections / self.total_detections
    
    def get_average_detection_time(self) -> float:
        """Get average detection time"""
        if not self.detection_times:
            return 0.0
        return sum(self.detection_times) / len(self.detection_times)
    
    def reset(self) -> None:
        """Reset all statistics"""
        self.total_detections = 0
        self.successful_detections = 0
        self.gender_distribution.clear()
        self.age_distribution.clear()
        self.average_confidence = 0.0
        self.detection_times.clear()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'total_detections': self.total_detections,
            'successful_detections': self.successful_detections,
            'success_rate': self.get_success_rate(),
            'gender_distribution': self.gender_distribution,
            'age_distribution': self.age_distribution,
            'average_confidence': self.average_confidence,
            'average_detection_time': self.get_average_detection_time()
        }
