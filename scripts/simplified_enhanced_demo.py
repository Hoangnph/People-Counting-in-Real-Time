#!/usr/bin/env python3
"""
Simplified Enhanced Demo Script

A simplified version of the enhanced demo that works reliably.
"""

import cv2
import numpy as np
import sys
import os
import argparse
import logging
from datetime import datetime
from collections import defaultdict

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

logging.basicConfig(level=logging.INFO, format="[INFO] %(message)s")
logger = logging.getLogger(__name__)

def parse_arguments():
    ap = argparse.ArgumentParser()
    ap.add_argument("-p", "--prototxt", required=True,
        help="path to Caffe 'deploy' prototxt file for main detector")
    ap.add_argument("-m", "--model", required=True,
        help="path to Caffe pre-trained model for main detector")
    ap.add_argument("-i", "--input", type=str,
        help="path to optional input video file")
    ap.add_argument("-o", "--output", type=str,
        help="path to optional output video file")
    ap.add_argument("-c", "--confidence", type=float, default=0.4,
        help="minimum probability to filter weak detections for main detector")
    ap.add_argument("-s", "--skip-frames", type=int, default=30,
        help="# of skip frames between main detections")
    ap.add_argument("--demographics-skip", type=int, default=30,
        help="# of skip frames between demographics detections")
    ap.add_argument("--face-conf", type=float, default=0.5,
        help="minimum probability to filter weak face detections for demographics")
    ap.add_argument("--gender-age-conf", type=float, default=0.5,
        help="minimum probability to filter weak gender/age predictions")
    args = vars(ap.parse_args())
    return args

def main():
    args = parse_arguments()
    
    print("=" * 60)
    print("SIMPLIFIED ENHANCED DEMO")
    print("=" * 60)
    
    # Load Haar Cascade for face detection
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    
    # Load gender and age models
    gender_proto = 'models/gender_ages_detection/gender_classification/gender_deploy.prototxt'
    gender_model = 'models/gender_ages_detection/gender_classification/gender_net.caffemodel'
    age_proto = 'models/gender_ages_detection/age_classification/age_deploy.prototxt'
    age_model = 'models/gender_ages_detection/age_classification/age_net.caffemodel'
    
    try:
        gender_net = cv2.dnn.readNetFromCaffe(gender_proto, gender_model)
        age_net = cv2.dnn.readNetFromCaffe(age_proto, age_model)
        logger.info("✅ Gender and age models loaded successfully!")
    except Exception as e:
        logger.error(f"❌ Failed to load models: {e}")
        return 1
    
    # Load main detector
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
    
    # Initialize video writer
    writer = None
    if args["output"] is not None:
        fourcc = cv2.VideoWriter_fourcc(*"MJPG")
        writer = cv2.VideoWriter(args["output"], fourcc, 20, (W, H), True)

    # Gender and age labels
    gender_labels = ['Male', 'Female']
    age_labels = ['(0-2)', '(4-6)', '(8-12)', '(15-20)', '(25-32)', '(38-43)', '(48-53)', '(60-100)']
    
    # Tracking variables
    frame_count = 0
    total_up = 0
    total_down = 0
    current_count = 0
    
    # Demographics tracking
    demographics_history = defaultdict(list)
    stable_demographics = {}
    
    logger.info("Starting video processing...")
    print("Press 'q' to quit, 'p' to pause, 's' to save frame")
    
    while True:
        ret, frame = vs.read()
        if not ret:
            break
        
        frame_count += 1
        
        # Process main detection every skip_frames
        if frame_count % args["skip_frames"] == 0:
            # Resize frame for faster processing
            frame_resized = cv2.resize(frame, (300, 300))
            blob = cv2.dnn.blobFromImage(frame_resized, 0.007843, (300, 300), 127.5)
            net.setInput(blob)
            detections = net.forward()
            
            # Process detections
            for i in np.arange(0, detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                
                if confidence > args["confidence"]:
                    idx = int(detections[0, 0, i, 1])
                    
                    if idx == 15:  # Person class
                        box = detections[0, 0, i, 3:7] * np.array([W, H, W, H])
                        (startX, startY, endX, endY) = box.astype("int")
                        
                        # Simple counting logic (crossing middle line)
                        centroid = ((startX + endX) // 2, (startY + endY) // 2)
                        
                        if centroid[1] < H // 2:
                            total_up += 1
                            current_count += 1
                            logger.info(f"Person up: Total={total_up}, Current={current_count}")
                        else:
                            total_down += 1
                            current_count -= 1
                            logger.info(f"Person down: Total={total_down}, Current={current_count}")
        
        # Process demographics every demographics_skip frames
        if frame_count % args["demographics_skip"] == 0:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            if len(faces) > 0:
                logger.info(f"Frame {frame_count}: Detected {len(faces)} faces")
                
                # Process each face
                for i, (x, y, w, h) in enumerate(faces):
                    # Extract face ROI
                    face_roi = frame[y:y+h, x:x+w]
                    
                    # Resize to model input size
                    face_resized = cv2.resize(face_roi, (227, 227))
                    
                    # Create blob for prediction
                    blob = cv2.dnn.blobFromImage(face_resized, 1.0, (227, 227), (78.4263377603, 87.7689143744, 114.895847746))
                    
                    # Predict gender
                    gender_net.setInput(blob)
                    gender_preds = gender_net.forward()
                    gender_idx = np.argmax(gender_preds[0])
                    gender_confidence = gender_preds[0][gender_idx]
                    
                    # Predict age
                    age_net.setInput(blob)
                    age_preds = age_net.forward()
                    age_idx = np.argmax(age_preds[0])
                    age_confidence = age_preds[0][age_idx]
                    
                    predicted_gender = gender_labels[gender_idx]
                    predicted_age = age_labels[age_idx]
                    
                    # Only use if confidence is high enough
                    if gender_confidence > args["gender_age_conf"] and age_confidence > args["gender_age_conf"]:
                        face_id = f"face_{i}_{frame_count}"
                        demographics_history[face_id].append({
                            'gender': predicted_gender,
                            'age': predicted_age,
                            'gender_confidence': gender_confidence,
                            'age_confidence': age_confidence,
                            'frame': frame_count
                        })
                        
                        # Simple consensus: if we have 1+ predictions, use the most recent
                        if len(demographics_history[face_id]) >= 1:
                            stable_demographics[face_id] = demographics_history[face_id][-1]
                            logger.info(f"  ✅ Face {i}: {predicted_gender} ({gender_confidence:.2f}), {predicted_age} ({age_confidence:.2f})")
                        
                        # Draw face rectangle and text
                        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                        text = f"{predicted_gender}, {predicted_age}"
                        cv2.putText(frame, text, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        
        # Draw counting line
        cv2.line(frame, (0, H // 2), (W, H // 2), (0, 255, 0), 2)
        cv2.putText(frame, "Prediction border - Entrance", (10, H // 2 - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        # Draw statistics
        info = [
            ("Exit", total_up),
            ("Enter", total_down),
            ("Status", "Alert" if current_count > 10 else "Normal"),
            ("Total people inside", current_count),
        ]
        
        for (i, (k, v)) in enumerate(info):
            text = "{}: {}".format(k, v)
            cv2.putText(frame, text, (10, H - ((i * 20) + 20)),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        # Draw demographics statistics
        male_count = sum(1 for d in stable_demographics.values() if d['gender'] == 'Male')
        female_count = sum(1 for d in stable_demographics.values() if d['gender'] == 'Female')
        
        cv2.putText(frame, f"Male: {male_count}, Female: {female_count}", (W - 200, H - 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        
        # Write output frame
        if writer is not None:
            writer.write(frame)

        # Display frame
        cv2.imshow("Simplified Enhanced Demo", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("p"):
            cv2.waitKey(-1)  # Pause until any key is pressed
        elif key == ord("s"):
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"simplified_frame_{timestamp}.jpg"
            cv2.imwrite(filename, frame)
            logger.info(f"Saved frame to {filename}")

    # Cleanup
    vs.release()
    if writer is not None:
        writer.release()
    cv2.destroyAllWindows()
    
    print("\n" + "=" * 60)
    print("FINAL STATISTICS")
    print("=" * 60)
    print(f"Total people in: {total_down}")
    print(f"Total people out: {total_up}")
    print(f"Current people: {current_count}")
    print(f"Stable demographics: {len(stable_demographics)}")
    
    male_count = sum(1 for d in stable_demographics.values() if d['gender'] == 'Male')
    female_count = sum(1 for d in stable_demographics.values() if d['gender'] == 'Female')
    print(f"Male: {male_count}, Female: {female_count}")
    
    logger.info("Demo finished.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
