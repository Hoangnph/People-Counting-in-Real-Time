# src/utils/enhanced_display.py

import cv2
import numpy as np
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

from src.trackers.enhanced_trackable_object import EnhancedTrackableObject
from src.counters.enhanced_people_counter import EnhancedPeopleCounter, DemographicsCountingStats
from src.models.demographics import DemographicsResult

logger = logging.getLogger(__name__)

class EnhancedDisplay:
    """
    Enhanced display manager that maintains original format while adding demographics.
    
    This class handles:
    - Original people counter display format
    - Demographics information overlay
    - Object tracking visualization
    - Status and statistics display
    """
    
    def __init__(self, frame_width: int, frame_height: int):
        """
        Initialize enhanced display.
        
        Args:
            frame_width: Width of the video frame
            frame_height: Height of the video frame
        """
        self.frame_width = frame_width
        self.frame_height = frame_height
        
        # Display configuration
        self.font_scale = 0.6
        self.font_thickness = 2
        self.line_thickness = 2
        
        # Colors (BGR format)
        self.colors = {
            'white': (255, 255, 255),
            'black': (0, 0, 0),
            'green': (0, 255, 0),
            'red': (0, 0, 255),
            'blue': (255, 0, 0),
            'yellow': (0, 255, 255),
            'cyan': (255, 255, 0),
            'magenta': (255, 0, 255)
        }
        
        logger.info(f"EnhancedDisplay initialized (frame: {frame_width}x{frame_height})")
    
    def draw_frame(self, 
                   frame: np.ndarray,
                   objects: Dict[int, Tuple[int, int]],
                   trackable_objects: Dict[int, EnhancedTrackableObject],
                   counter: EnhancedPeopleCounter,
                   status: str,
                   demographics_stats: DemographicsCountingStats) -> np.ndarray:
        """
        Draw the complete frame with all information.
        
        Args:
            frame: Video frame to draw on
            objects: Dictionary of object IDs to centroids
            trackable_objects: Dictionary of enhanced trackable objects
            counter: Enhanced people counter
            status: Current system status
            demographics_stats: Demographics statistics
            
        Returns:
            np.ndarray: Frame with all drawings
        """
        # Draw counting line
        counter.draw_counting_line(frame)
        
        # Draw tracked objects
        self._draw_tracked_objects(frame, objects, trackable_objects)
        
        # Draw original status information (left side)
        self._draw_original_status(frame, counter, status)
        
        # Draw demographics information (right side)
        self._draw_demographics_info(frame, demographics_stats)
        
        # Draw alert if threshold exceeded
        self._draw_alert(frame, counter)
        
        return frame
    
    def _draw_tracked_objects(self, 
                            frame: np.ndarray,
                            objects: Dict[int, Tuple[int, int]],
                            trackable_objects: Dict[int, EnhancedTrackableObject]):
        """
        Draw tracked objects with demographics information.
        
        Args:
            frame: Video frame to draw on
            objects: Dictionary of object IDs to centroids
            trackable_objects: Dictionary of enhanced trackable objects
        """
        for object_id, centroid in objects.items():
            trackable_obj = trackable_objects.get(object_id)
            
            # Draw object ID and centroid
            text = f"ID {object_id}"
            cv2.putText(frame, text, (centroid[0] - 10, centroid[1] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 2)
            cv2.circle(frame, (centroid[0], centroid[1]), 4, self.colors['white'], -1)
            
            # Draw demographics if available
            if trackable_obj and trackable_obj.final_demographics:
                demographics = trackable_obj.final_demographics
                confidence = trackable_obj.demographics_confidence
                
                # Prepare demographics text
                gender_text = demographics.gender or 'Unknown'
                age_text = demographics.age_range or 'Unknown'
                confidence_text = f"{confidence:.2f}"
                
                # Draw demographics background
                text_y = centroid[1] - 30
                text_x = centroid[0] - 50
                
                # Background rectangle
                cv2.rectangle(frame, 
                             (text_x - 5, text_y - 20), 
                             (text_x + 100, text_y + 5), 
                             self.colors['black'], -1)
                
                # Demographics text
                demographics_text = f"{gender_text}, {age_text}"
                cv2.putText(frame, demographics_text, (text_x, text_y),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, self.colors['green'], 1)
                
                # Confidence text
                cv2.putText(frame, confidence_text, (text_x, text_y + 15),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.3, self.colors['yellow'], 1)
    
    def _draw_original_status(self, 
                            frame: np.ndarray,
                            counter: EnhancedPeopleCounter,
                            status: str):
        """
        Draw original status information (left side).
        
        Args:
            frame: Video frame to draw on
            counter: Enhanced people counter
            status: Current system status
        """
        # Original status information
        info_status = [
            ("Exit", counter.total_up),
            ("Enter", counter.total_down),
            ("Status", status),
        ]
        
        # Draw status information
        for (i, (k, v)) in enumerate(info_status):
            text = f"{k}: {v}"
            y_pos = self.frame_height - ((i * 20) + 20)
            cv2.putText(frame, text, (10, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, self.font_scale, 
                       self.colors['black'], self.font_thickness)
        
        # Total people inside
        total_people = counter.demographics_stats.current_people
        total_text = f"Total people inside: {total_people}"
        cv2.putText(frame, total_text, (265, self.frame_height - 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, self.font_scale, 
                   self.colors['white'], self.font_thickness)
    
    def _draw_demographics_info(self, 
                              frame: np.ndarray,
                              demographics_stats: DemographicsCountingStats):
        """
        Draw demographics information (right side).
        
        Args:
            frame: Video frame to draw on
            demographics_stats: Demographics statistics
        """
        # Demographics information
        info_demographics = [
            ("Male In", demographics_stats.total_male_in),
            ("Female In", demographics_stats.total_female_in),
            ("Male Out", demographics_stats.total_male_out),
            ("Female Out", demographics_stats.total_female_out),
            ("Current Male", demographics_stats.current_male),
            ("Current Female", demographics_stats.current_female),
        ]
        
        # Draw demographics information
        for (i, (k, v)) in enumerate(info_demographics):
            text = f"{k}: {v}"
            y_pos = self.frame_height - ((i * 20) + 20)
            x_pos = self.frame_width - 200  # Right side
            cv2.putText(frame, text, (x_pos, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, 
                       self.colors['yellow'], 1)
    
    def _draw_alert(self, frame: np.ndarray, counter: EnhancedPeopleCounter):
        """
        Draw alert if threshold exceeded.
        
        Args:
            frame: Video frame to draw on
            counter: Enhanced people counter
        """
        if counter.is_alert_threshold_exceeded():
            alert_text = counter.get_alert_message()
            cv2.putText(frame, f"-{alert_text}-", 
                       (10, self.frame_height - 80),
                       cv2.FONT_HERSHEY_COMPLEX, 0.5, 
                       self.colors['red'], 2)
    
    def draw_demographics_summary(self, 
                                frame: np.ndarray,
                                demographics_stats: DemographicsCountingStats):
        """
        Draw a detailed demographics summary.
        
        Args:
            frame: Video frame to draw on
            demographics_stats: Demographics statistics
        """
        # Summary text
        summary_text = [
            f"Total Male In: {demographics_stats.total_male_in}",
            f"Total Female In: {demographics_stats.total_female_in}",
            f"Total Male Out: {demographics_stats.total_male_out}",
            f"Total Female Out: {demographics_stats.total_female_out}",
            f"Current Male: {demographics_stats.current_male}",
            f"Current Female: {demographics_stats.current_female}",
            f"Current Total: {demographics_stats.current_people}"
        ]
        
        # Draw summary
        for i, text in enumerate(summary_text):
            y_pos = 30 + (i * 25)
            cv2.putText(frame, text, (10, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, 
                       self.colors['cyan'], 2)
    
    def draw_frame_info(self, 
                       frame: np.ndarray,
                       frame_count: int,
                       total_frames: int,
                       fps: float):
        """
        Draw frame information.
        
        Args:
            frame: Video frame to draw on
            frame_count: Current frame number
            total_frames: Total number of frames
            fps: Current FPS
        """
        # Frame information
        frame_text = f"Frame: {frame_count}/{total_frames}"
        fps_text = f"FPS: {fps:.1f}"
        time_text = f"Time: {frame_count/fps:.1f}s"
        
        # Draw frame info
        cv2.putText(frame, frame_text, (10, self.frame_height - 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
        cv2.putText(frame, fps_text, (10, self.frame_height - 100),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
        cv2.putText(frame, time_text, (10, self.frame_height - 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, self.colors['white'], 1)
    
    def draw_instructions(self, frame: np.ndarray):
        """
        Draw instructions for user interaction.
        
        Args:
            frame: Video frame to draw on
        """
        instructions = [
            "Press 'q' to quit",
            "Press 'p' to pause",
            "Press 's' to save frame",
            "Press 'r' to reset counters"
        ]
        
        for i, instruction in enumerate(instructions):
            y_pos = 30 + (i * 20)
            x_pos = self.frame_width - 200
            cv2.putText(frame, instruction, (x_pos, y_pos), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, 
                       self.colors['white'], 1)
    
    def get_display_configuration(self) -> dict:
        """
        Get current display configuration.
        
        Returns:
            dict: Display configuration
        """
        return {
            'frame_width': self.frame_width,
            'frame_height': self.frame_height,
            'font_scale': self.font_scale,
            'font_thickness': self.font_thickness,
            'line_thickness': self.line_thickness,
            'colors': self.colors
        }
    
    def update_configuration(self, **kwargs):
        """
        Update display configuration.
        
        Args:
            **kwargs: Configuration parameters to update
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
                logger.info(f"Updated display {key} to {value}")
            else:
                logger.warning(f"Unknown display configuration parameter: {key}")
    
    def __str__(self) -> str:
        """String representation."""
        return f"EnhancedDisplay({self.frame_width}x{self.frame_height})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return self.__str__()
