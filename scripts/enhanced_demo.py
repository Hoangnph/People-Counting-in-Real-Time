#!/usr/bin/env python3
"""
Enhanced People Counter with Demographics Detection

This script integrates demographics detection with the original people counter system,
maintaining the original display format while adding demographics tracking.
"""

import cv2
import numpy as np
import sys
import os
import time
import argparse
import logging
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.trackers.enhanced_trackable_object import EnhancedTrackableObject
from src.trackers.demographics_tracker import DemographicsTracker
from src.counters.enhanced_people_counter import EnhancedPeopleCounter
from src.utils.enhanced_display import EnhancedDisplay
from src.utils.enhanced_demographics_logger import EnhancedDemographicsLogger
from src.utils.geometric_utils import (
    calculate_iou, calculate_centroid, euclidean_distance
)

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def parse_arguments():
    """Parse command line arguments."""
    ap = argparse.ArgumentParser(description='Enhanced People Counter with Demographics Detection')
    ap.add_argument("-p", "--prototxt", required=True,
        help="path to Caffe 'deploy' prototxt file")
    ap.add_argument("-m", "--model", required=True,
        help="path to Caffe pre-trained model")
    ap.add_argument("-i", "--input", type=str,
        help="path to optional input video file")
    ap.add_argument("-o", "--output", type=str,
        help="path to optional output video file")
    ap.add_argument("-c", "--confidence", type=float, default=0.4,
        help="minimum probability to filter weak detections")
    ap.add_argument("-s", "--skip-frames", type=int, default=30,
        help="# of skip frames between detections")
    ap.add_argument("--demographics-skip", type=int, default=30,
        help="# of skip frames between demographics detections")
    ap.add_argument("--face-conf", type=float, default=0.7,
        help="minimum probability for face detection")
    ap.add_argument("--gender-age-conf", type=float, default=0.7,
        help="minimum probability for gender/age prediction")
    ap.add_argument("--consensus-threshold", type=int, default=5,
        help="number of consistent predictions needed for consensus")
    ap.add_argument("--alert-threshold", type=int, default=10,
        help="threshold for alert notifications")
    ap.add_argument("--log-dir", type=str, default="utils/data/logs",
        help="directory for log files")
    ap.add_argument("--no-display", action="store_true",
        help="disable video display")
    ap.add_argument("--no-logging", action="store_true",
        help="disable CSV logging")
    
    return vars(ap.parse_args())

def main():
    """Main function."""
    args = parse_arguments()
    
    print("Enhanced People Counter with Demographics Detection")
    print("=" * 60)
    
    # Initialize MobileNet SSD detector
    CLASSES = ["background", "aeroplane", "bicycle", "bird", "boat",
        "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
        "dog", "horse", "motorbike", "person", "pottedplant", "sheep",
        "sofa", "train", "tvmonitor"]
    
    net = cv2.dnn.readNetFromCaffe(args["prototxt"], args["model"])
    
    # Initialize video stream
    if not args.get("input", False):
        logger.info("Starting webcam stream...")
        vs = cv2.VideoCapture(0)
        if not vs.isOpened():
            logger.error("Failed to open webcam.")
            return 1
    else:
        logger.info(f"Starting video file: {args['input']}...")
        vs = cv2.VideoCapture(args["input"])
        if not vs.isOpened():
            logger.error(f"Failed to open video file: {args['input']}.")
            return 1
    
    # Get frame dimensions
    W = int(vs.get(cv2.CAP_PROP_FRAME_WIDTH))
    H = int(vs.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(vs.get(cv2.CAP_PROP_FPS))
    total_frames = int(vs.get(cv2.CAP_PROP_FRAME_COUNT))
    
    logger.info(f"Video: {W}x{H}, {fps} FPS, {total_frames} frames")
    
    # Initialize video writer
    writer = None
    if args["output"] is not None:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(args["output"], fourcc, fps, (W, H), True)
        logger.info(f"Output video: {args['output']}")
    
    # Initialize enhanced components
    demographics_tracker = DemographicsTracker(
        face_confidence_threshold=args["face_conf"],
        gender_age_confidence_threshold=args["gender_age_conf"],
        consensus_threshold=args["consensus_threshold"],
        update_interval=args["demographics_skip"]
    )
    
    people_counter = EnhancedPeopleCounter(H, W, args["alert_threshold"])
    display = EnhancedDisplay(W, H)
    
    demographics_logger = EnhancedDemographicsLogger(args["log_dir"]) if not args["no_logging"] else None
    
    # Initialize tracking variables
    trackable_objects = {}
    total_frames_processed = 0
    
    # Initialize empty lists for logging
    move_in = []
    in_time = []
    move_out = []
    out_time = []
    
    logger.info("Starting video processing...")
    print("Press 'q' to quit, 'p' to pause, 's' to save frame, 'r' to reset counters")
    
    try:
        while True:
            ret, frame = vs.read()
            if not ret:
                break
            
            total_frames_processed += 1
            
            # Resize frame for processing
            frame = cv2.resize(frame, (W, H))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Initialize status and rectangles
            status = "Waiting"
            rects = []
            
            # Object detection (every skip_frames)
            if total_frames_processed % args["skip_frames"] == 0:
                status = "Detecting"
                
                # Convert frame to blob and detect objects
                blob = cv2.dnn.blobFromImage(frame, 0.007843, (W, H), 127.5)
                net.setInput(blob)
                detections = net.forward()
                
                # Process detections
                for i in np.arange(0, detections.shape[2]):
                    confidence = detections[0, 0, i, 2]
                    
                    if confidence > args["confidence"]:
                        idx = int(detections[0, 0, i, 1])
                        
                        if CLASSES[idx] == "person":
                            box = detections[0, 0, i, 3:7] * np.array([W, H, W, H])
                            (startX, startY, endX, endY) = box.astype("int")
                            rects.append((startX, startY, endX, endY))
            
            # FIX: Enhanced tracking with object persistence
            objects = {}
            
            if len(rects) > 0:
                # DETECTION FRAME: IoU + Centroid matching
                matched_ids = set()
                
                for rect in rects:
                    bbox = rect
                    centroid = calculate_centroid(bbox)
                    
                    best_match = None
                    best_score = 0
                    
                    for obj_id, trackable_obj in trackable_objects.items():
                        if obj_id in matched_ids or trackable_obj.last_bbox is None:
                            continue
                        
                        # IoU matching
                        iou = calculate_iou(bbox, trackable_obj.last_bbox)
                        
                        # Centroid distance
                        last_centroid = trackable_obj.centroids[-1]
                        cent_dist = euclidean_distance(centroid, last_centroid)
                        cent_similarity = 1.0 / (1.0 + cent_dist / 100.0)
                        
                        # Combined score: 70% IoU + 30% centroid
                        score = 0.7 * iou + 0.3 * cent_similarity
                        
                        if score > best_score and score > 0.3:
                            best_score = score
                            best_match = obj_id
                    
                    if best_match is not None:
                        # Update existing
                        trackable_objects[best_match].update_with_bbox(
                            centroid, bbox, total_frames_processed
                        )
                        objects[best_match] = centroid
                        matched_ids.add(best_match)
                    else:
                        # Create new
                        new_id = max(trackable_objects.keys()) + 1 if trackable_objects else 1
                        trackable_objects[new_id] = EnhancedTrackableObject(new_id, centroid, bbox)
                        objects[new_id] = centroid
            
            else:
                # SKIP FRAME: Maintain with prediction
                for obj_id, trackable_obj in list(trackable_objects.items()):
                    trackable_obj.update_predicted(total_frames_processed)
                    
                    if not trackable_obj.should_deregister(max_missed=60):  # Increased from 30
                        objects[obj_id] = trackable_obj.centroids[-1]
            
            # Cleanup stale objects
            objects_to_remove = [
                obj_id for obj_id, obj in trackable_objects.items()
                if obj.should_deregister(max_missed=60)  # Increased from 30
            ]
            for obj_id in objects_to_remove:
                del trackable_objects[obj_id]
                logger.info(f"Deregistered stale object: {obj_id}")
            
            # Update demographics for tracked objects (AFTER bbox updates)
            if demographics_tracker:
                logger.debug(f"Updating demographics for {len(trackable_objects)} objects")
                updated_demographics = demographics_tracker.update_trackable_objects(
                    trackable_objects, frame, total_frames_processed
                )
                logger.debug(f"Demographics tracker returned {len(updated_demographics)} updates")
                
                # Log demographics predictions
                if demographics_logger:
                    for object_id, demographics in updated_demographics.items():
                        logger.info(f"Demographics update for ID {object_id}: {demographics.gender} (conf: {demographics.gender_confidence:.3f})")
                        demographics_logger.log_demographics_prediction(object_id, demographics)
            
            # Update people counter
            demographics_stats = people_counter.update(objects, trackable_objects)
            
            # Log counting events
            if demographics_logger:
                recent_events = people_counter.get_recent_events(1)
                for event in recent_events:
                    demographics_logger.log_demographics_event(event)
                    
                    # Update logging lists
                    if event.direction == 'down':  # Entering
                        move_in.append(str(people_counter.total_down))
                        in_time.append(event.timestamp.strftime("%Y-%m-%d %H:%M"))
                    elif event.direction == 'up':  # Exiting
                        move_out.append(str(people_counter.total_up))
                        out_time.append(event.timestamp.strftime("%Y-%m-%d %H:%M"))
            
            # Draw frame
            if not args["no_display"]:
                frame = display.draw_frame(
                    frame, objects, trackable_objects, people_counter, status, demographics_stats
                )
                
                # Draw frame info
                display.draw_frame_info(frame, total_frames_processed, total_frames, fps)
                
                # Draw instructions
                display.draw_instructions(frame)
            
            # Write frame
            if writer:
                writer.write(frame)
            
            # Show frame
            if not args["no_display"]:
                cv2.imshow("Enhanced People Counter with Demographics", frame)
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                elif key == ord("p"):
                    print("Paused. Press any key to continue...")
                    cv2.waitKey(0)
                elif key == ord("s"):
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"enhanced_frame_{timestamp}.jpg"
                    cv2.imwrite(filename, frame)
                    print(f"Frame saved: {filename}")
                elif key == ord("r"):
                    people_counter.reset_counters()
                    trackable_objects.clear()
                    print("Counters reset!")
            
            # Progress update
            if total_frames_processed % (fps * 5) == 0:  # Every 5 seconds
                progress = (total_frames_processed / total_frames) * 100 if total_frames > 0 else 0
                print(f"Progress: {progress:.1f}% ({total_frames_processed}/{total_frames} frames)")
    
    except KeyboardInterrupt:
        print("\n⚠️ Processing interrupted by user")
    
    finally:
        # Cleanup
        vs.release()
        if writer:
            writer.release()
        cv2.destroyAllWindows()
        
        # Final logging
        if demographics_logger:
            demographics_logger.log_counting_data(move_in, in_time, move_out, out_time, demographics_stats)
            demographics_logger.log_demographics_statistics(demographics_stats)
            
            # Export report
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_path = f"demographics_report_{timestamp}.csv"
            demographics_logger.export_demographics_report(report_path)
            print(f"Demographics report exported: {report_path}")
    
    # Print final statistics
    print("\n" + "=" * 60)
    print("Final Statistics")
    print("=" * 60)
    
    summary = people_counter.get_demographics_summary()
    print(f"Total people in: {summary['total_people_in']}")
    print(f"Total people out: {summary['total_people_out']}")
    print(f"Current people: {summary['current_people']}")
    print(f"Male in: {summary['total_male_in']}, Female in: {summary['total_female_in']}")
    print(f"Male out: {summary['total_male_out']}, Female out: {summary['total_female_out']}")
    print(f"Current male: {summary['current_male']}, Current female: {summary['current_female']}")
    print(f"Total events: {summary['total_events']}")
    
    if demographics_tracker:
        stats = demographics_tracker.get_demographics_statistics(trackable_objects)
        print(f"\nDemographics Statistics:")
        print(f"Objects with demographics: {stats['objects_with_demographics']}")
        print(f"Objects with stable demographics: {stats['objects_with_stable_demographics']}")
        print(f"Average confidence: {stats['average_confidence']:.2f}")
        print(f"Total predictions: {stats['total_predictions']}")
    
    print(f"\n✅ Processing completed!")
    if args["output"]:
        print(f"Output saved to: {args['output']}")
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
