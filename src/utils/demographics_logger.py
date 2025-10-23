"""
Demographics Logging Module

Provides dual CSV logging system for demographics data:
1. Primary CSV: Extends existing counting_data.csv with demographics columns
2. Analytics CSV: Detailed demographics analytics log
"""

import csv
import os
import threading
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Import demographics models
try:
    from ..models.demographics import DemographicsResult
except ImportError:
    DemographicsResult = None


class DemographicsLogger:
    """
    Thread-safe dual CSV logger for demographics data.
    
    Provides two logging streams:
    1. Primary CSV: Extends counting data with demographics
    2. Analytics CSV: Detailed demographics analytics
    """
    
    def __init__(self, primary_csv_path: str = 'data/logs/counting_data.csv',
                 analytics_csv_path: str = 'data/logs/gender_age_analytics.csv'):
        """
        Initialize the logger.
        
        Args:
            primary_csv_path: Path to primary counting CSV
            analytics_csv_path: Path to analytics CSV
        """
        self.primary_csv_path = primary_csv_path
        self.analytics_csv_path = analytics_csv_path
        
        # Thread lock for thread-safe writing
        self._lock = threading.Lock()
        
        # Ensure directories exist
        self._ensure_directories()
        
        # Initialize CSV files with headers
        self._initialize_csv_files()
        
        logger.info(f"DemographicsLogger initialized")
        logger.info(f"Primary CSV: {self.primary_csv_path}")
        logger.info(f"Analytics CSV: {self.analytics_csv_path}")
    
    def _ensure_directories(self) -> None:
        """Ensure log directories exist."""
        Path(self.primary_csv_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.analytics_csv_path).parent.mkdir(parents=True, exist_ok=True)
    
    def _initialize_csv_files(self) -> None:
        """Initialize CSV files with headers if they don't exist."""
        with self._lock:
            # Initialize primary CSV
            if not os.path.exists(self.primary_csv_path):
                self._write_primary_header()
            
            # Initialize analytics CSV
            if not os.path.exists(self.analytics_csv_path):
                self._write_analytics_header()
    
    def _write_primary_header(self) -> None:
        """Write header for primary CSV."""
        headers = [
            "Move In", "In Time", "Move Out", "Out Time",
            "Gender", "Age Range", "Gender Confidence", "Age Confidence", "Detection Quality"
        ]
        
        with open(self.primary_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL)
            writer.writerow(headers)
        
        logger.info("Primary CSV header written")
    
    def _write_analytics_header(self) -> None:
        """Write header for analytics CSV."""
        headers = [
            "Timestamp", "Object_ID", "Direction", "Frame_Number",
            "Gender", "Gender_Confidence", "Age_Range", "Age_Confidence",
            "Detection_Quality", "Face_BBox_X1", "Face_BBox_Y1", "Face_BBox_X2", "Face_BBox_Y2",
            "Processing_Time", "Session_ID"
        ]
        
        with open(self.analytics_csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL)
            writer.writerow(headers)
        
        logger.info("Analytics CSV header written")
    
    def log_counting_event(self, event_data: Dict[str, Any], demographics: Optional[DemographicsResult] = None) -> None:
        """
        Log a counting event with demographics to primary CSV.
        
        Args:
            event_data: Dictionary containing counting event data
            demographics: Optional demographics result
        """
        with self._lock:
            try:
                # Prepare row data
                row = [
                    event_data.get('move_in', ''),
                    event_data.get('in_time', ''),
                    event_data.get('move_out', ''),
                    event_data.get('out_time', '')
                ]
                
                # Add demographics data if available
                if demographics:
                    row.extend([
                        demographics.gender,
                        demographics.age_range,
                        f"{demographics.gender_confidence:.3f}",
                        f"{demographics.age_confidence:.3f}",
                        f"{demographics.detection_quality:.3f}"
                    ])
                else:
                    row.extend(['', '', '', '', ''])  # Empty demographics columns
                
                # Write to primary CSV
                with open(self.primary_csv_path, 'a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f, quoting=csv.QUOTE_ALL)
                    writer.writerow(row)
                
                logger.debug(f"Logged counting event with demographics to primary CSV")
                
            except Exception as e:
                logger.error(f"Failed to log counting event: {e}")
    
    def log_analytics(self, object_id: int, demographics: DemographicsResult, 
                     frame_number: int, direction: str = '', 
                     processing_time: float = 0.0, session_id: str = '') -> None:
        """
        Log detailed analytics data.
        
        Args:
            object_id: ID of tracked object
            demographics: Demographics result
            frame_number: Frame number
            direction: Movement direction
            processing_time: Time taken for processing
            session_id: Session identifier
        """
        with self._lock:
            try:
                # Prepare row data
                row = [
                    datetime.now().isoformat(),
                    object_id,
                    direction,
                    frame_number,
                    demographics.gender,
                    f"{demographics.gender_confidence:.3f}",
                    demographics.age_range,
                    f"{demographics.age_confidence:.3f}",
                    f"{demographics.detection_quality:.3f}",
                    demographics.face_bbox[0],  # x1
                    demographics.face_bbox[1],  # y1
                    demographics.face_bbox[2],  # x2
                    demographics.face_bbox[3],  # y2
                    f"{processing_time:.3f}",
                    session_id
                ]
                
                # Write to analytics CSV
                with open(self.analytics_csv_path, 'a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f, quoting=csv.QUOTE_ALL)
                    writer.writerow(row)
                
                logger.debug(f"Logged analytics for object {object_id}")
                
            except Exception as e:
                logger.error(f"Failed to log analytics: {e}")
    
    def log_demographics_detection(self, object_id: int, demographics: DemographicsResult,
                                 frame_number: int, processing_time: float = 0.0) -> None:
        """
        Log a demographics detection event.
        
        Args:
            object_id: ID of tracked object
            demographics: Demographics result
            frame_number: Frame number
            processing_time: Time taken for detection
        """
        self.log_analytics(
            object_id=object_id,
            demographics=demographics,
            frame_number=frame_number,
            direction='detection',
            processing_time=processing_time,
            session_id=f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
    
    def flush(self) -> None:
        """Ensure all data is written to disk."""
        # CSV files are automatically flushed when closed
        # This method is here for compatibility with other logging systems
        pass
    
    def get_log_statistics(self) -> Dict[str, Any]:
        """Get statistics about logged data."""
        try:
            # Count primary CSV rows
            primary_count = 0
            if os.path.exists(self.primary_csv_path):
                with open(self.primary_csv_path, 'r', encoding='utf-8') as f:
                    primary_count = sum(1 for _ in f) - 1  # Subtract header
            
            # Count analytics CSV rows
            analytics_count = 0
            if os.path.exists(self.analytics_csv_path):
                with open(self.analytics_csv_path, 'r', encoding='utf-8') as f:
                    analytics_count = sum(1 for _ in f) - 1  # Subtract header
            
            return {
                'primary_csv_rows': primary_count,
                'analytics_csv_rows': analytics_count,
                'primary_csv_path': self.primary_csv_path,
                'analytics_csv_path': self.analytics_csv_path,
                'files_exist': {
                    'primary': os.path.exists(self.primary_csv_path),
                    'analytics': os.path.exists(self.analytics_csv_path)
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get log statistics: {e}")
            return {}
    
    def clear_logs(self) -> None:
        """Clear all log files (use with caution)."""
        with self._lock:
            try:
                if os.path.exists(self.primary_csv_path):
                    os.remove(self.primary_csv_path)
                    logger.info("Primary CSV cleared")
                
                if os.path.exists(self.analytics_csv_path):
                    os.remove(self.analytics_csv_path)
                    logger.info("Analytics CSV cleared")
                
                # Reinitialize headers
                self._initialize_csv_files()
                
            except Exception as e:
                logger.error(f"Failed to clear logs: {e}")
    
    def export_analytics_summary(self, output_path: str) -> None:
        """
        Export analytics summary to a separate file.
        
        Args:
            output_path: Path for summary file
        """
        try:
            if not os.path.exists(self.analytics_csv_path):
                logger.warning("Analytics CSV does not exist")
                return
            
            # Read analytics data
            gender_counts = {}
            age_counts = {}
            total_detections = 0
            avg_confidence = 0.0
            
            with open(self.analytics_csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    total_detections += 1
                    
                    gender = row['Gender']
                    age = row['Age_Range']
                    confidence = float(row['Detection_Quality'])
                    
                    gender_counts[gender] = gender_counts.get(gender, 0) + 1
                    age_counts[age] = age_counts.get(age, 0) + 1
                    avg_confidence += confidence
            
            if total_detections > 0:
                avg_confidence /= total_detections
            
            # Write summary
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("Demographics Analytics Summary\n")
                f.write("=" * 40 + "\n\n")
                f.write(f"Total Detections: {total_detections}\n")
                f.write(f"Average Confidence: {avg_confidence:.3f}\n\n")
                
                f.write("Gender Distribution:\n")
                for gender, count in gender_counts.items():
                    percentage = (count / total_detections) * 100
                    f.write(f"  {gender}: {count} ({percentage:.1f}%)\n")
                
                f.write("\nAge Distribution:\n")
                for age, count in age_counts.items():
                    percentage = (count / total_detections) * 100
                    f.write(f"  {age}: {count} ({percentage:.1f}%)\n")
            
            logger.info(f"Analytics summary exported to {output_path}")
            
        except Exception as e:
            logger.error(f"Failed to export analytics summary: {e}")
