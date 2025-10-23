"""
People Counter with Demographics Integration

Main integration class that combines person detection, tracking,
and demographics detection into a unified pipeline.
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Tuple, Optional
from datetime import datetime
import time

# Import existing modules
from ..detectors.base import MobileNetSSDDetector, Detection
from ..detectors.gender_age_detector import GenderAgeDetector
from ..trackers.base import TrackingManager, TrackableObject
from ..utils.demographics_logger import DemographicsLogger
from ..models.demographics import DemographicsResult
from ..config.demographics_config import load_config, is_demographics_enabled

logger = logging.getLogger(__name__)


class PeopleCounterWithDemographics:
    """
    Main integration class for people counting with demographics detection.
    
    Combines:
    - Person detection (MobileNetSSD)
    - Object tracking (CentroidTracker + CorrelationTracker)
    - Demographics detection (Gender & Age)
    - Dual CSV logging
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the people counter with demographics.
        
        Args:
            config: Configuration dictionary (if None, loads default config)
        """
        # Load configuration
        self.config = config or load_config()
        
        # Initialize components
        self.person_detector = None
        self.demographics_detector = None
        self.tracker = None
        self.logger = None
        
        # Processing state
        self.frame_count = 0
        self.skip_frames = self.config.get('skip_frames', 30)
        self.demographics_enabled = is_demographics_enabled()
        
        # Statistics
        self.stats = {
            'total_frames': 0,
            'total_persons_detected': 0,
            'total_demographics_detected': 0,
            'total_counting_events': 0,
            'start_time': datetime.now(),
            'fps_history': []
        }
        
        # Initialize components
        self._initialize_components()
        
        logger.info("PeopleCounterWithDemographics initialized")
        logger.info(f"Demographics enabled: {self.demographics_enabled}")
        logger.info(f"Skip frames: {self.skip_frames}")
    
    def _initialize_components(self) -> None:
        """Initialize all required components."""
        try:
            # Initialize person detector
            self.person_detector = MobileNetSSDDetector(
                confidence_threshold=self.config.get('person_confidence_threshold', 0.4)
            )
            
            # Load person detection model
            prototxt_path = 'detector/MobileNetSSD_deploy.prototxt'
            model_path = 'detector/MobileNetSSD_deploy.caffemodel'
            
            if not self.person_detector.load_model(prototxt_path, model_path):
                raise RuntimeError("Failed to load person detection model")
            
            logger.info("✓ Person detector initialized")
            
            # Initialize demographics detector if enabled
            if self.demographics_enabled:
                self.demographics_detector = GenderAgeDetector(
                    model_dir=self.config.get('model_dir', 'models/gender_ages_detection'),
                    face_conf_threshold=self.config.get('face_confidence_threshold', 0.7)
                )
                
                if not self.demographics_detector.load_models():
                    logger.warning("Failed to load demographics models, disabling demographics")
                    self.demographics_enabled = False
                    self.demographics_detector = None
                else:
                    logger.info("✓ Demographics detector initialized")
            
            # Initialize tracker
            self.tracker = TrackingManager(
                max_disappeared=self.config.get('max_disappeared', 40),
                max_distance=self.config.get('max_distance', 50)
            )
            logger.info("✓ Tracker initialized")
            
            # Initialize logger
            logging_config = self.config.get('logging', {})
            self.logger = DemographicsLogger(
                primary_csv_path=logging_config.get('primary_csv_path', 'data/logs/counting_data.csv'),
                analytics_csv_path=logging_config.get('analytics_csv_path', 'data/logs/gender_age_analytics.csv')
            )
            logger.info("✓ Logger initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise
    
    def process_frame(self, frame: np.ndarray) -> Dict[str, any]:
        """
        Process a single frame.
        
        Args:
            frame: Input frame
            
        Returns:
            Dictionary containing processing results
        """
        start_time = time.time()
        self.frame_count += 1
        self.stats['total_frames'] += 1
        
        results = {
            'frame_number': self.frame_count,
            'persons_detected': 0,
            'demographics_detected': 0,
            'counting_events': 0,
            'processing_time': 0.0,
            'fps': 0.0
        }
        
        try:
            # Step 1: Detect persons
            detections = self.person_detector.detect(frame)
            person_detections = [det for det in detections if det.class_name.lower() == 'person']
            results['persons_detected'] = len(person_detections)
            self.stats['total_persons_detected'] += len(person_detections)
            
            # Step 2: Update tracking
            person_bboxes = [det.bbox for det in person_detections]
            tracked_objects = self.tracker.update_with_detections(
                frame, person_detections, self.skip_frames, self.frame_count
            )
            
            # Step 3: Detect demographics (every N frames)
            if self.demographics_enabled and self.frame_count % self.skip_frames == 0:
                self._process_demographics(frame, tracked_objects)
            
            # Step 4: Check for counting events and log
            counting_events = self._check_counting_events(tracked_objects)
            results['counting_events'] = len(counting_events)
            self.stats['total_counting_events'] += len(counting_events)
            
            # Calculate processing time and FPS
            processing_time = time.time() - start_time
            results['processing_time'] = processing_time
            results['fps'] = 1.0 / processing_time if processing_time > 0 else 0.0
            
            # Update FPS history
            self.stats['fps_history'].append(results['fps'])
            if len(self.stats['fps_history']) > 100:  # Keep last 100 FPS measurements
                self.stats['fps_history'] = self.stats['fps_history'][-100:]
            
            logger.debug(f"Frame {self.frame_count}: {results['persons_detected']} persons, "
                        f"{results['demographics_detected']} demographics, "
                        f"{results['counting_events']} events, "
                        f"{results['fps']:.1f} FPS")
            
        except Exception as e:
            logger.error(f"Error processing frame {self.frame_count}: {e}")
            results['error'] = str(e)
        
        return results
    
    def _process_demographics(self, frame: np.ndarray, tracked_objects: Dict[int, Tuple[int, int]]) -> None:
        """
        Process demographics for tracked objects.
        
        Args:
            frame: Input frame
            tracked_objects: Dictionary of tracked objects
        """
        if not self.demographics_detector:
            return
        
        demographics_count = 0
        
        for object_id, centroid in tracked_objects.items():
            try:
                # Get trackable object
                trackable_obj = self.tracker.get_trackable_object(object_id)
                if not trackable_obj:
                    continue
                
                # Skip if already has demographics
                if trackable_obj.has_demographics():
                    continue
                
                # Estimate person bounding box from centroid
                # This is a simplified approach - in practice, you'd want to store
                # the original detection bounding box
                person_bbox = self._estimate_person_bbox(centroid, frame.shape)
                
                # Detect demographics
                demographics_result = self.demographics_detector.process_person(frame, person_bbox)
                
                if demographics_result and demographics_result.is_valid():
                    # Add to trackable object
                    trackable_obj.add_demographics(
                        demographics_result, 
                        self.config.get('consensus_strategy', 'highest_confidence')
                    )
                    
                    # Log analytics
                    self.logger.log_demographics_detection(
                        object_id=object_id,
                        demographics=demographics_result,
                        frame_number=self.frame_count,
                        processing_time=0.0  # Could measure this if needed
                    )
                    
                    demographics_count += 1
                    self.stats['total_demographics_detected'] += 1
                    
                    logger.debug(f"Detected demographics for object {object_id}: "
                               f"{demographics_result.gender}, {demographics_result.age_range}")
                
            except Exception as e:
                logger.error(f"Error processing demographics for object {object_id}: {e}")
        
        logger.debug(f"Processed demographics for {demographics_count} objects")
    
    def _estimate_person_bbox(self, centroid: Tuple[int, int], frame_shape: Tuple[int, int, int]) -> Tuple[int, int, int, int]:
        """
        Estimate person bounding box from centroid.
        
        This is a simplified approach. In practice, you'd want to store
        the original detection bounding box with the trackable object.
        
        Args:
            centroid: Object centroid
            frame_shape: Frame shape (height, width, channels)
            
        Returns:
            Estimated bounding box (x1, y1, x2, y2)
        """
        cx, cy = centroid
        h, w = frame_shape[:2]
        
        # Estimate person size (rough approximation)
        person_width = min(100, w // 8)
        person_height = min(150, h // 6)
        
        x1 = max(0, cx - person_width // 2)
        y1 = max(0, cy - person_height // 2)
        x2 = min(w, cx + person_width // 2)
        y2 = min(h, cy + person_height // 2)
        
        return (x1, y1, x2, y2)
    
    def _check_counting_events(self, tracked_objects: Dict[int, Tuple[int, int]]) -> List[Dict]:
        """
        Check for counting events and log them.
        
        Args:
            tracked_objects: Dictionary of tracked objects
            
        Returns:
            List of counting events
        """
        events = []
        
        # This is a simplified counting logic
        # In practice, you'd implement proper line crossing detection
        for object_id, centroid in tracked_objects.items():
            trackable_obj = self.tracker.get_trackable_object(object_id)
            if not trackable_obj or trackable_obj.counted:
                continue
            
            # Simple counting logic based on position
            # In practice, you'd implement proper line crossing detection
            if self._is_crossing_counting_line(centroid, trackable_obj):
                # Determine direction (simplified)
                direction = 'in' if centroid[1] > trackable_obj.centroids[0][1] else 'out'
                
                # Create counting event
                event = {
                    'object_id': object_id,
                    'direction': direction,
                    'timestamp': datetime.now(),
                    'demographics': trackable_obj.get_current_demographics()
                }
                
                # Log counting event
                self.logger.log_counting_event(
                    event_data={
                        'move_in': 1 if direction == 'in' else 0,
                        'in_time': event['timestamp'].isoformat() if direction == 'in' else '',
                        'move_out': 1 if direction == 'out' else 0,
                        'out_time': event['timestamp'].isoformat() if direction == 'out' else ''
                    },
                    demographics=event['demographics']
                )
                
                # Mark as counted
                trackable_obj.counted = True
                events.append(event)
                
                logger.info(f"Counting event: {direction} - Object {object_id}")
        
        return events
    
    def _is_crossing_counting_line(self, centroid: Tuple[int, int], trackable_obj: TrackableObject) -> bool:
        """
        Check if object is crossing the counting line.
        
        This is a simplified implementation. In practice, you'd implement
        proper line crossing detection based on the counting line position.
        
        Args:
            centroid: Current centroid
            trackable_obj: Trackable object
            
        Returns:
            True if crossing counting line
        """
        # Simplified logic - in practice, implement proper line crossing
        if len(trackable_obj.centroids) < 2:
            return False
        
        # Check if object has moved significantly
        prev_centroid = trackable_obj.centroids[-2]
        movement = abs(centroid[1] - prev_centroid[1])
        
        # Simple threshold-based crossing detection
        return movement > 50  # pixels
    
    def get_statistics(self) -> Dict[str, any]:
        """Get processing statistics."""
        current_time = datetime.now()
        runtime = (current_time - self.stats['start_time']).total_seconds()
        
        avg_fps = sum(self.stats['fps_history']) / len(self.stats['fps_history']) if self.stats['fps_history'] else 0
        
        return {
            'runtime_seconds': runtime,
            'total_frames': self.stats['total_frames'],
            'total_persons_detected': self.stats['total_persons_detected'],
            'total_demographics_detected': self.stats['total_demographics_detected'],
            'total_counting_events': self.stats['total_counting_events'],
            'average_fps': avg_fps,
            'current_fps': self.stats['fps_history'][-1] if self.stats['fps_history'] else 0,
            'demographics_enabled': self.demographics_enabled,
            'skip_frames': self.skip_frames,
            'tracking_stats': self.tracker.get_demographics_statistics() if self.tracker else {}
        }
    
    def reset_statistics(self) -> None:
        """Reset all statistics."""
        self.stats = {
            'total_frames': 0,
            'total_persons_detected': 0,
            'total_demographics_detected': 0,
            'total_counting_events': 0,
            'start_time': datetime.now(),
            'fps_history': []
        }
        
        if self.demographics_detector:
            self.demographics_detector.reset_statistics()
        
        logger.info("Statistics reset")
    
    def is_ready(self) -> bool:
        """Check if the system is ready for processing."""
        return (
            self.person_detector is not None and
            self.tracker is not None and
            self.logger is not None and
            (not self.demographics_enabled or self.demographics_detector is not None)
        )
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        logger.info("Cleaning up resources...")
        
        if self.logger:
            self.logger.flush()
        
        logger.info("Cleanup completed")
