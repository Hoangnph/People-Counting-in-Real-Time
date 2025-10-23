# src/utils/enhanced_demographics_logger.py

import os
import csv
import datetime
import logging
from typing import List, Dict, Any, Optional
from itertools import zip_longest

from src.models.demographics import DemographicsResult
from src.counters.enhanced_people_counter import DemographicsCountingEvent, DemographicsCountingStats

logger = logging.getLogger(__name__)

class EnhancedDemographicsLogger:
    """
    Enhanced demographics logger with comprehensive CSV logging.
    
    This class handles:
    - Original counting data logging
    - Demographics-enhanced CSV logging
    - Event-based logging
    - Statistics logging
    - Multiple log file formats
    """
    
    def __init__(self, base_log_dir: str = "utils/data/logs"):
        """
        Initialize enhanced demographics logger.
        
        Args:
            base_log_dir: Base directory for log files
        """
        self.base_log_dir = base_log_dir
        os.makedirs(base_log_dir, exist_ok=True)
        
        # Log file paths
        self.counting_log_path = os.path.join(base_log_dir, "counting_data.csv")
        self.demographics_log_path = os.path.join(base_log_dir, "demographics_data.csv")
        self.events_log_path = os.path.join(base_log_dir, "demographics_events.csv")
        self.statistics_log_path = os.path.join(base_log_dir, "demographics_statistics.csv")
        
        logger.info(f"EnhancedDemographicsLogger initialized (log_dir: {base_log_dir})")
    
    def log_counting_data(self, 
                         move_in: List[str], 
                         in_time: List[str],
                         move_out: List[str], 
                         out_time: List[str],
                         demographics_stats: DemographicsCountingStats):
        """
        Log counting data with demographics information.
        
        Args:
            move_in: List of people entering
            in_time: List of entry times
            move_out: List of people exiting
            out_time: List of exit times
            demographics_stats: Demographics statistics
        """
        # Prepare data with demographics
        data = [
            move_in, in_time, move_out, out_time,
            [demographics_stats.total_male_in] * len(move_in),
            [demographics_stats.total_female_in] * len(move_in),
            [demographics_stats.total_male_out] * len(move_out),
            [demographics_stats.total_female_out] * len(move_out)
        ]
        
        # Transpose data to align columns properly
        export_data = zip_longest(*data, fillvalue='')
        
        # Headers
        headers = [
            "Move In", "In Time", "Move Out", "Out Time",
            "Male In", "Female In", "Male Out", "Female Out"
        ]
        
        # Write to file
        with open(self.counting_log_path, 'w', newline='') as myfile:
            wr = csv.writer(myfile, quoting=csv.QUOTE_ALL)
            wr.writerow(headers)
            wr.writerows(export_data)
        
        logger.info(f"Counting data logged to {self.counting_log_path}")
    
    def log_demographics_event(self, event: DemographicsCountingEvent):
        """
        Log a demographics counting event.
        
        Args:
            event: Demographics counting event
        """
        # Prepare event data
        event_data = {
            'timestamp': event.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'object_id': event.object_id,
            'direction': event.direction,
            'gender': event.demographics.gender if event.demographics else 'Unknown',
            'age': event.demographics.age_range if event.demographics else 'Unknown',
            'gender_confidence': f"{event.demographics.gender_confidence:.2f}" if event.demographics and event.demographics.gender_confidence else "",
            'age_confidence': f"{event.demographics.age_confidence:.2f}" if event.demographics and event.demographics.age_confidence else "",
            'overall_confidence': f"{event.confidence:.2f}"
        }
        
        # Write to demographics events log
        self._write_event_to_csv(self.events_log_path, event_data)
        
        logger.debug(f"Demographics event logged: {event_data}")
    
    def log_demographics_statistics(self, 
                                   demographics_stats: DemographicsCountingStats,
                                   timestamp: Optional[datetime.datetime] = None):
        """
        Log demographics statistics.
        
        Args:
            demographics_stats: Demographics statistics
            timestamp: Timestamp for the statistics (default: now)
        """
        if timestamp is None:
            timestamp = datetime.datetime.now()
        
        # Prepare statistics data
        stats_data = {
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'total_male_in': demographics_stats.total_male_in,
            'total_female_in': demographics_stats.total_female_in,
            'total_male_out': demographics_stats.total_male_out,
            'total_female_out': demographics_stats.total_female_out,
            'current_male': demographics_stats.current_male,
            'current_female': demographics_stats.current_female,
            'total_people_in': demographics_stats.total_people_in,
            'total_people_out': demographics_stats.total_people_out,
            'current_people': demographics_stats.current_people
        }
        
        # Write to statistics log
        self._write_event_to_csv(self.statistics_log_path, stats_data)
        
        logger.info(f"Demographics statistics logged: {stats_data}")
    
    def log_demographics_prediction(self, 
                                  object_id: int,
                                  demographics: DemographicsResult,
                                  timestamp: Optional[datetime.datetime] = None):
        """
        Log a demographics prediction.
        
        Args:
            object_id: Object ID
            demographics: Demographics prediction
            timestamp: Timestamp for the prediction (default: now)
        """
        if timestamp is None:
            timestamp = datetime.datetime.now()
        
        # Prepare prediction data
        prediction_data = {
            'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'object_id': object_id,
            'gender': demographics.gender or 'Unknown',
            'age': demographics.age_range or 'Unknown',
            'gender_confidence': f"{demographics.gender_confidence:.2f}" if demographics.gender_confidence else "",
            'age_confidence': f"{demographics.age_confidence:.2f}" if demographics.age_confidence else "",
            'overall_confidence': f"{(demographics.gender_confidence + demographics.age_confidence) / 2:.2f}" if demographics.gender_confidence and demographics.age_confidence else ""
        }
        
        # Write to demographics log
        self._write_event_to_csv(self.demographics_log_path, prediction_data)
        
        logger.debug(f"Demographics prediction logged: {prediction_data}")
    
    def _write_event_to_csv(self, file_path: str, data: Dict[str, Any]):
        """
        Write event data to CSV file.
        
        Args:
            file_path: Path to CSV file
            data: Event data dictionary
        """
        # Check if file exists and get headers
        headers = list(data.keys())
        file_exists = os.path.exists(file_path)
        
        # Write to file
        with open(file_path, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            
            # Write header if file is new
            if not file_exists:
                writer.writeheader()
            
            # Write data
            writer.writerow(data)
    
    def get_log_summary(self) -> Dict[str, Any]:
        """
        Get a summary of log files.
        
        Returns:
            Dict[str, Any]: Log summary
        """
        summary = {
            'counting_log': {
                'path': self.counting_log_path,
                'exists': os.path.exists(self.counting_log_path),
                'size': os.path.getsize(self.counting_log_path) if os.path.exists(self.counting_log_path) else 0
            },
            'demographics_log': {
                'path': self.demographics_log_path,
                'exists': os.path.exists(self.demographics_log_path),
                'size': os.path.getsize(self.demographics_log_path) if os.path.exists(self.demographics_log_path) else 0
            },
            'events_log': {
                'path': self.events_log_path,
                'exists': os.path.exists(self.events_log_path),
                'size': os.path.getsize(self.events_log_path) if os.path.exists(self.events_log_path) else 0
            },
            'statistics_log': {
                'path': self.statistics_log_path,
                'exists': os.path.exists(self.statistics_log_path),
                'size': os.path.getsize(self.statistics_log_path) if os.path.exists(self.statistics_log_path) else 0
            }
        }
        
        return summary
    
    def read_demographics_events(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Read demographics events from log file.
        
        Args:
            limit: Maximum number of events to read
            
        Returns:
            List[Dict[str, Any]]: List of events
        """
        events = []
        
        if not os.path.exists(self.events_log_path):
            return events
        
        try:
            with open(self.events_log_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    events.append(row)
                    if limit and len(events) >= limit:
                        break
        except Exception as e:
            logger.error(f"Error reading demographics events: {e}")
        
        return events
    
    def read_demographics_statistics(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Read demographics statistics from log file.
        
        Args:
            limit: Maximum number of statistics to read
            
        Returns:
            List[Dict[str, Any]]: List of statistics
        """
        statistics = []
        
        if not os.path.exists(self.statistics_log_path):
            return statistics
        
        try:
            with open(self.statistics_log_path, 'r', newline='') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    statistics.append(row)
                    if limit and len(statistics) >= limit:
                        break
        except Exception as e:
            logger.error(f"Error reading demographics statistics: {e}")
        
        return statistics
    
    def clear_logs(self):
        """Clear all log files."""
        log_files = [
            self.counting_log_path,
            self.demographics_log_path,
            self.events_log_path,
            self.statistics_log_path
        ]
        
        for log_file in log_files:
            if os.path.exists(log_file):
                os.remove(log_file)
                logger.info(f"Cleared log file: {log_file}")
    
    def export_demographics_report(self, output_path: str):
        """
        Export a comprehensive demographics report.
        
        Args:
            output_path: Path for the output report
        """
        try:
            with open(output_path, 'w', newline='') as f:
                writer = csv.writer(f)
                
                # Write header
                writer.writerow(['Demographics Report', 'Generated', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
                writer.writerow([])
                
                # Write statistics
                writer.writerow(['Statistics'])
                statistics = self.read_demographics_statistics()
                if statistics:
                    writer.writerow(statistics[0].keys())  # Headers
                    for stat in statistics:
                        writer.writerow(stat.values())
                
                writer.writerow([])
                
                # Write events
                writer.writerow(['Events'])
                events = self.read_demographics_events()
                if events:
                    writer.writerow(events[0].keys())  # Headers
                    for event in events:
                        writer.writerow(event.values())
            
            logger.info(f"Demographics report exported to {output_path}")
            
        except Exception as e:
            logger.error(f"Error exporting demographics report: {e}")
    
    def __str__(self) -> str:
        """String representation."""
        return f"EnhancedDemographicsLogger({self.base_log_dir})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return self.__str__()
