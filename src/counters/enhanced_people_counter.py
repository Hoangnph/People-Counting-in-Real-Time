# src/counters/enhanced_people_counter.py

import cv2
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

from src.trackers.enhanced_trackable_object import EnhancedTrackableObject
from src.models.demographics import DemographicsResult

logger = logging.getLogger(__name__)

@dataclass
class DemographicsCountingStats:
    """Statistics for demographics counting."""
    total_male_in: int = 0
    total_female_in: int = 0
    total_male_out: int = 0
    total_female_out: int = 0
    current_male: int = 0
    current_female: int = 0
    total_people_in: int = 0
    total_people_out: int = 0
    current_people: int = 0

@dataclass
class DemographicsCountingEvent:
    """Demographics counting event."""
    timestamp: datetime
    direction: str  # 'in' or 'out'
    object_id: int
    demographics: Optional[DemographicsResult] = None
    confidence: float = 0.0

class EnhancedPeopleCounter:
    """
    Enhanced people counter with demographics tracking.
    
    This class extends the original people counter to include:
    - Demographics-based counting (male/female in/out)
    - Current demographics statistics
    - Demographics event logging
    - Integration with existing counting logic
    """
    
    def __init__(self, frame_height: int, frame_width: int, alert_threshold: int = 10):
        """
        Initialize enhanced people counter.
        
        Args:
            frame_height: Height of the video frame
            frame_width: Width of the video frame
            alert_threshold: Threshold for alert notifications
        """
        self.frame_height = frame_height
        self.frame_width = frame_width
        self.alert_threshold = alert_threshold
        
        # Original counting stats
        self.total_up = 0
        self.total_down = 0
        self.current_count = 0
        
        # Enhanced demographics stats
        self.demographics_stats = DemographicsCountingStats()
        
        # Event logging
        self.counting_events: List[DemographicsCountingEvent] = []
        
        # Counting line (center of frame)
        self.counting_line_y = frame_height // 2
        
        logger.info(f"EnhancedPeopleCounter initialized (frame: {frame_width}x{frame_height})")
    
    def update(self, 
               objects: Dict[int, Tuple[int, int]], 
               trackable_objects: Dict[int, EnhancedTrackableObject]) -> DemographicsCountingStats:
        """
        Update counting statistics based on tracked objects.
        
        Args:
            objects: Dictionary of object IDs to centroids
            trackable_objects: Dictionary of enhanced trackable objects
            
        Returns:
            DemographicsCountingStats: Updated demographics statistics
        """
        # Update current count
        self.current_count = len(objects)
        
        # Process each tracked object
        for object_id, centroid in objects.items():
            trackable_obj = trackable_objects.get(object_id)
            
            if trackable_obj is None:
                continue
            
            # Check if object has crossed the counting line
            if not trackable_obj.counted:
                direction = self._determine_direction(trackable_obj, centroid)
                
                if direction:
                    self._process_counting_event(trackable_obj, direction)
        
        # Update demographics statistics
        self._update_demographics_stats(trackable_objects)
        
        return self.demographics_stats
    
    def _determine_direction(self, 
                           trackable_obj: EnhancedTrackableObject, 
                           centroid: Tuple[int, int]) -> Optional[str]:
        """
        Determine if object has crossed the counting line.
        
        Args:
            trackable_obj: The trackable object
            centroid: Current centroid position
            
        Returns:
            Optional[str]: 'up' or 'down' if crossed, None otherwise
        """
        if len(trackable_obj.centroids) < 2:
            return None
        
        # Calculate direction from recent centroids
        recent_centroids = trackable_obj.centroids[-10:]  # Last 10 centroids
        if len(recent_centroids) < 2:
            return None
        
        # Calculate average y movement
        y_coords = [c[1] for c in recent_centroids]
        y_movement = np.mean(np.diff(y_coords))
        
        # Check if object crossed the counting line
        current_y = centroid[1]
        
        # Moving up and crossed line from below
        if y_movement < -5 and current_y < self.counting_line_y:
            return 'up'
        
        # Moving down and crossed line from above
        elif y_movement > 5 and current_y > self.counting_line_y:
            return 'down'
        
        return None
    
    def _process_counting_event(self, 
                              trackable_obj: EnhancedTrackableObject, 
                              direction: str):
        """
        Process a counting event for a trackable object.
        
        Args:
            trackable_obj: The trackable object
            direction: Direction of movement ('up' or 'down')
        """
        # Mark as counted
        trackable_obj.counted = True
        trackable_obj.direction = direction
        
        # Get demographics
        demographics = trackable_obj.final_demographics
        confidence = trackable_obj.demographics_confidence
        
        # Create counting event
        event = DemographicsCountingEvent(
            timestamp=datetime.now(),
            direction=direction,
            object_id=trackable_obj.objectID,
            demographics=demographics,
            confidence=confidence
        )
        
        # Add to events list
        self.counting_events.append(event)
        
        # Update counters
        if direction == 'up':  # Person exiting
            self.total_up += 1
            self.demographics_stats.total_people_out += 1
            
            if demographics and demographics.gender:
                if demographics.gender == 'Male':
                    self.demographics_stats.total_male_out += 1
                    self.demographics_stats.current_male = max(0, self.demographics_stats.current_male - 1)
                elif demographics.gender == 'Female':
                    self.demographics_stats.total_female_out += 1
                    self.demographics_stats.current_female = max(0, self.demographics_stats.current_female - 1)
        
        elif direction == 'down':  # Person entering
            self.total_down += 1
            self.demographics_stats.total_people_in += 1
            
            if demographics and demographics.gender:
                if demographics.gender == 'Male':
                    self.demographics_stats.total_male_in += 1
                    self.demographics_stats.current_male += 1
                elif demographics.gender == 'Female':
                    self.demographics_stats.total_female_in += 1
                    self.demographics_stats.current_female += 1
        
        # Update current people count
        self.demographics_stats.current_people = (
            self.demographics_stats.current_male + 
            self.demographics_stats.current_female
        )
        
        # Log the event
        gender_str = demographics.gender if demographics else 'Unknown'
        age_str = demographics.age_range if demographics else 'Unknown'
        logger.info(f"Person {direction}: ID={trackable_obj.objectID}, "
                   f"Gender={gender_str}, Age={age_str}, Confidence={confidence:.2f}")
    
    def _update_demographics_stats(self, 
                                  trackable_objects: Dict[int, EnhancedTrackableObject]):
        """
        Update demographics statistics based on current trackable objects.
        
        Args:
            trackable_objects: Dictionary of enhanced trackable objects
        """
        # Reset current counts
        self.demographics_stats.current_male = 0
        self.demographics_stats.current_female = 0
        
        # Count current demographics
        for trackable_obj in trackable_objects.values():
            if trackable_obj.final_demographics and trackable_obj.final_demographics.gender:
                if trackable_obj.final_demographics.gender == 'Male':
                    self.demographics_stats.current_male += 1
                elif trackable_obj.final_demographics.gender == 'Female':
                    self.demographics_stats.current_female += 1
        
        # Update current people count
        self.demographics_stats.current_people = (
            self.demographics_stats.current_male + 
            self.demographics_stats.current_female
        )
    
    def get_demographics_summary(self) -> dict:
        """
        Get a summary of demographics statistics.
        
        Returns:
            dict: Demographics summary
        """
        return {
            'total_male_in': self.demographics_stats.total_male_in,
            'total_female_in': self.demographics_stats.total_female_in,
            'total_male_out': self.demographics_stats.total_male_out,
            'total_female_out': self.demographics_stats.total_female_out,
            'current_male': self.demographics_stats.current_male,
            'current_female': self.demographics_stats.current_female,
            'total_people_in': self.demographics_stats.total_people_in,
            'total_people_out': self.demographics_stats.total_people_out,
            'current_people': self.demographics_stats.current_people,
            'total_events': len(self.counting_events)
        }
    
    def get_recent_events(self, limit: int = 10) -> List[DemographicsCountingEvent]:
        """
        Get recent counting events.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List[DemographicsCountingEvent]: Recent events
        """
        return self.counting_events[-limit:] if self.counting_events else []
    
    def get_events_by_direction(self, direction: str) -> List[DemographicsCountingEvent]:
        """
        Get events by direction.
        
        Args:
            direction: 'in' or 'out'
            
        Returns:
            List[DemographicsCountingEvent]: Events in the specified direction
        """
        return [event for event in self.counting_events if event.direction == direction]
    
    def get_events_by_gender(self, gender: str) -> List[DemographicsCountingEvent]:
        """
        Get events by gender.
        
        Args:
            gender: 'Male' or 'Female'
            
        Returns:
            List[DemographicsCountingEvent]: Events for the specified gender
        """
        return [event for event in self.counting_events 
                if event.demographics and event.demographics.gender == gender]
    
    def reset_counters(self):
        """Reset all counters."""
        self.total_up = 0
        self.total_down = 0
        self.current_count = 0
        self.demographics_stats = DemographicsCountingStats()
        self.counting_events.clear()
        logger.info("Enhanced people counter reset")
    
    def is_alert_threshold_exceeded(self) -> bool:
        """
        Check if alert threshold is exceeded.
        
        Returns:
            bool: True if threshold exceeded
        """
        return self.demographics_stats.current_people >= self.alert_threshold
    
    def get_alert_message(self) -> str:
        """
        Get alert message if threshold exceeded.
        
        Returns:
            str: Alert message or empty string
        """
        if self.is_alert_threshold_exceeded():
            return f"ALERT: People limit exceeded ({self.demographics_stats.current_people}/{self.alert_threshold})"
        return ""
    
    def draw_counting_line(self, frame: np.ndarray):
        """
        Draw the counting line on the frame.
        
        Args:
            frame: Video frame to draw on
        """
        cv2.line(frame, (0, self.counting_line_y), (self.frame_width, self.counting_line_y), (0, 0, 0), 3)
        cv2.putText(frame, "-Prediction border - Entrance-", 
                   (10, self.frame_height - 200),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    def __str__(self) -> str:
        """String representation."""
        return (f"EnhancedPeopleCounter(total_up={self.total_up}, "
                f"total_down={self.total_down}, "
                f"current={self.demographics_stats.current_people}, "
                f"male_in={self.demographics_stats.total_male_in}, "
                f"female_in={self.demographics_stats.total_female_in})")
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return self.__str__()
