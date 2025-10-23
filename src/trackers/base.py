"""
Core tracking module for object tracking.

This module provides tracking functionality using centroid tracking
and correlation tracking algorithms, extended with demographics support.
"""

import numpy as np
import dlib
from typing import Dict, List, Tuple, Optional
from collections import OrderedDict
from scipy.spatial import distance as dist
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Import demographics models
try:
    from ..models.demographics import DemographicsResult, DemographicsHistory
except ImportError:
    # Fallback for when demographics module is not available
    DemographicsResult = None
    DemographicsHistory = None


class TrackableObject:
    """Represents a trackable object with its history and demographics."""
    
    def __init__(self, object_id: int, centroid: Tuple[int, int], class_name: str = "person"):
        self.object_id = object_id
        self.centroids = [centroid]
        self.class_name = class_name
        self.counted = False
        self.direction = None  # 'up' or 'down'
        self.first_seen = None
        self.last_seen = None
        
        # Demographics attributes
        self.demographics_history = DemographicsHistory() if DemographicsHistory else None
        self.best_demographics = None
        self.demographics_detected = False
        self.last_demographics_update = None
    
    def update_centroid(self, centroid: Tuple[int, int]) -> None:
        """Update object centroid."""
        self.centroids.append(centroid)
        self.last_seen = centroid
    
    def get_direction(self, current_centroid: Tuple[int, int]) -> str:
        """Determine movement direction based on centroid history."""
        if len(self.centroids) < 2:
            return "unknown"
        
        # Calculate average y-coordinate of previous centroids
        prev_y = np.mean([c[1] for c in self.centroids[:-1]])
        current_y = current_centroid[1]
        
        if current_y < prev_y:
            return "up"
        elif current_y > prev_y:
            return "down"
        else:
            return "stationary"
    
    def add_demographics(self, result: DemographicsResult, strategy: str = 'highest_confidence') -> None:
        """
        Add demographics result to history and update best demographics.
        
        Args:
            result: DemographicsResult to add
            strategy: Strategy for selecting best result ('highest_confidence', 'most_recent', 'majority_vote')
        """
        if not self.demographics_history:
            logger.warning("DemographicsHistory not available")
            return
        
        # Add to history
        self.demographics_history.add_result(result)
        
        # Update best demographics
        self.best_demographics = self.demographics_history.get_best_result(strategy)
        self.demographics_detected = True
        self.last_demographics_update = datetime.now()
        
        logger.debug(f"Added demographics for object {self.object_id}: {result}")
    
    def get_consensus_demographics(self, strategy: str = 'highest_confidence') -> Optional[DemographicsResult]:
        """
        Get most reliable demographics from history.
        
        Args:
            strategy: Strategy for consensus ('highest_confidence', 'most_recent', 'majority_vote')
            
        Returns:
            DemographicsResult or None
        """
        if not self.demographics_history:
            return None
        
        return self.demographics_history.get_best_result(strategy)
    
    def get_current_demographics(self) -> Optional[DemographicsResult]:
        """Get current best demographics result."""
        return self.best_demographics
    
    def has_demographics(self) -> bool:
        """Check if object has demographics data."""
        return self.demographics_detected and self.best_demographics is not None
    
    def get_demographics_summary(self) -> dict:
        """Get summary of demographics data."""
        if not self.has_demographics():
            return {
                'has_demographics': False,
                'gender': None,
                'age_range': None,
                'confidence': 0.0,
                'history_count': 0
            }
        
        history_count = len(self.demographics_history.results) if self.demographics_history else 0
        
        return {
            'has_demographics': True,
            'gender': self.best_demographics.gender,
            'age_range': self.best_demographics.age_range,
            'confidence': self.best_demographics.detection_quality,
            'history_count': history_count,
            'last_update': self.last_demographics_update.isoformat() if self.last_demographics_update else None
        }
    
    def clear_demographics(self) -> None:
        """Clear all demographics data."""
        if self.demographics_history:
            self.demographics_history.clear()
        self.best_demographics = None
        self.demographics_detected = False
        self.last_demographics_update = None
    
    def __repr__(self) -> str:
        demographics_info = ""
        if self.has_demographics():
            demographics_info = f", demographics={self.best_demographics.gender}/{self.best_demographics.age_range}"
        
        return (f"TrackableObject(id={self.object_id}, "
                f"class={self.class_name}, "
                f"centroids={len(self.centroids)}{demographics_info})")


class CentroidTracker:
    """Centroid-based object tracker."""
    
    def __init__(self, max_disappeared: int = 50, max_distance: int = 50):
        self.next_object_id = 0
        self.objects = OrderedDict()
        self.disappeared = OrderedDict()
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
    
    def register(self, centroid: Tuple[int, int]) -> int:
        """Register a new object."""
        self.objects[self.next_object_id] = centroid
        self.disappeared[self.next_object_id] = 0
        object_id = self.next_object_id
        self.next_object_id += 1
        return object_id
    
    def deregister(self, object_id: int) -> None:
        """Deregister an object."""
        del self.objects[object_id]
        del self.disappeared[object_id]
    
    def update(self, rects: List[Tuple[int, int, int, int]]) -> Dict[int, Tuple[int, int]]:
        """Update tracker with new bounding boxes."""
        if len(rects) == 0:
            # Mark all existing objects as disappeared
            for object_id in list(self.disappeared.keys()):
                self.disappeared[object_id] += 1
                
                if self.disappeared[object_id] > self.max_disappeared:
                    self.deregister(object_id)
            
            return self.objects
        
        # Calculate centroids for input rectangles
        input_centroids = np.zeros((len(rects), 2), dtype="int")
        
        for i, (x1, y1, x2, y2) in enumerate(rects):
            c_x = int((x1 + x2) / 2.0)
            c_y = int((y1 + y2) / 2.0)
            input_centroids[i] = (c_x, c_y)
        
        # If no existing objects, register all input centroids
        if len(self.objects) == 0:
            for i in range(len(input_centroids)):
                self.register(input_centroids[i])
        
        else:
            # Match existing objects to input centroids
            object_ids = list(self.objects.keys())
            object_centroids = list(self.objects.values())
            
            # Calculate distance matrix
            D = dist.cdist(np.array(object_centroids), input_centroids)
            
            # Find minimum distances
            rows = D.min(axis=1).argsort()
            cols = D.argmin(axis=1)[rows]
            
            used_rows = set()
            used_cols = set()
            
            # Update existing objects
            for (row, col) in zip(rows, cols):
                if row in used_rows or col in used_cols:
                    continue
                
                if D[row, col] > self.max_distance:
                    continue
                
                object_id = object_ids[row]
                self.objects[object_id] = input_centroids[col]
                self.disappeared[object_id] = 0
                
                used_rows.add(row)
                used_cols.add(col)
            
            # Handle disappeared objects
            unused_rows = set(range(0, D.shape[0])).difference(used_rows)
            unused_cols = set(range(0, D.shape[1])).difference(used_cols)
            
            if D.shape[0] >= D.shape[1]:
                for row in unused_rows:
                    object_id = object_ids[row]
                    self.disappeared[object_id] += 1
                    
                    if self.disappeared[object_id] > self.max_disappeared:
                        self.deregister(object_id)
            
            else:
                for col in unused_cols:
                    self.register(input_centroids[col])
        
        return self.objects


class CorrelationTracker:
    """Dlib correlation tracker wrapper."""
    
    def __init__(self):
        self.trackers: List[dlib.correlation_tracker] = []
        self.tracker_objects: Dict[int, TrackableObject] = {}
        self.next_id = 0
    
    def add_tracker(self, frame: np.ndarray, bbox: Tuple[int, int, int, int], 
                   class_name: str = "person") -> int:
        """Add a new correlation tracker."""
        tracker = dlib.correlation_tracker()
        rect = dlib.rectangle(bbox[0], bbox[1], bbox[2], bbox[3])
        tracker.start_track(frame, rect)
        
        self.trackers.append(tracker)
        
        # Create trackable object
        centroid = ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)
        trackable_obj = TrackableObject(self.next_id, centroid, class_name)
        self.tracker_objects[self.next_id] = trackable_obj
        
        object_id = self.next_id
        self.next_id += 1
        
        return object_id
    
    def update(self, frame: np.ndarray) -> List[Tuple[int, Tuple[int, int, int, int]]]:
        """Update all trackers."""
        updated_trackers = []
        
        for i, tracker in enumerate(self.trackers):
            try:
                tracker.update(frame)
                pos = tracker.get_position()
                
                bbox = (int(pos.left()), int(pos.top()), 
                       int(pos.right()), int(pos.bottom()))
                
                # Update trackable object
                if i in self.tracker_objects:
                    centroid = ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)
                    self.tracker_objects[i].update_centroid(centroid)
                
                updated_trackers.append((i, bbox))
                
            except Exception as e:
                logger.error(f"Error updating tracker {i}: {e}")
        
        return updated_trackers
    
    def get_trackable_object(self, tracker_id: int) -> Optional[TrackableObject]:
        """Get trackable object by tracker ID."""
        return self.tracker_objects.get(tracker_id)
    
    def remove_tracker(self, tracker_id: int) -> None:
        """Remove a tracker."""
        if tracker_id < len(self.trackers):
            del self.trackers[tracker_id]
            if tracker_id in self.tracker_objects:
                del self.tracker_objects[tracker_id]


class TrackingManager:
    """Manages multiple tracking algorithms with demographics support."""
    
    def __init__(self, max_disappeared: int = 40, max_distance: int = 50):
        self.centroid_tracker = CentroidTracker(max_disappeared, max_distance)
        self.correlation_tracker = CorrelationTracker()
        self.trackable_objects: Dict[int, TrackableObject] = {}
    
    def update_with_detections(self, frame: np.ndarray, 
                             detections: List, skip_frames: int, 
                             frame_count: int) -> Dict[int, Tuple[int, int]]:
        """Update tracking with new detections."""
        rects = []
        
        # Run detection every skip_frames
        if frame_count % skip_frames == 0:
            # Clear existing correlation trackers
            self.correlation_tracker = CorrelationTracker()
            
            # Add new trackers for detections
            for detection in detections:
                bbox = detection.bbox
                tracker_id = self.correlation_tracker.add_tracker(
                    frame, bbox, detection.class_name
                )
                self.trackable_objects[tracker_id] = self.correlation_tracker.get_trackable_object(tracker_id)
        
        else:
            # Update existing trackers
            updated_trackers = self.correlation_tracker.update(frame)
            
            for tracker_id, bbox in updated_trackers:
                rects.append(bbox)
        
        # Update centroid tracker
        objects = self.centroid_tracker.update(rects)
        
        # Update trackable objects
        for object_id, centroid in objects.items():
            if object_id not in self.trackable_objects:
                self.trackable_objects[object_id] = TrackableObject(object_id, centroid)
            else:
                self.trackable_objects[object_id].update_centroid(centroid)
        
        return objects
    
    def get_trackable_object(self, object_id: int) -> Optional[TrackableObject]:
        """Get trackable object by ID."""
        return self.trackable_objects.get(object_id)
    
    def get_all_trackable_objects(self) -> Dict[int, TrackableObject]:
        """Get all trackable objects."""
        return self.trackable_objects.copy()
    
    def get_objects_with_demographics(self) -> Dict[int, TrackableObject]:
        """Get all trackable objects that have demographics data."""
        return {
            obj_id: obj for obj_id, obj in self.trackable_objects.items()
            if obj.has_demographics()
        }
    
    def get_demographics_statistics(self) -> dict:
        """Get statistics about demographics detection."""
        total_objects = len(self.trackable_objects)
        objects_with_demographics = len(self.get_objects_with_demographics())
        
        gender_distribution = {}
        age_distribution = {}
        
        for obj in self.trackable_objects.values():
            if obj.has_demographics():
                demographics = obj.get_current_demographics()
                gender = demographics.gender
                age = demographics.age_range
                
                gender_distribution[gender] = gender_distribution.get(gender, 0) + 1
                age_distribution[age] = age_distribution.get(age, 0) + 1
        
        return {
            'total_objects': total_objects,
            'objects_with_demographics': objects_with_demographics,
            'demographics_coverage': objects_with_demographics / total_objects if total_objects > 0 else 0,
            'gender_distribution': gender_distribution,
            'age_distribution': age_distribution
        }
