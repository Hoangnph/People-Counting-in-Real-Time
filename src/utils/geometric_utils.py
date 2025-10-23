from typing import Tuple, Optional
import numpy as np

def calculate_iou(bbox1: Tuple, bbox2: Tuple) -> float:
    """Calculate Intersection over Union"""
    x1, y1, x2, y2 = bbox1
    x1_, y1_, x2_, y2_ = bbox2
    
    xi1, yi1 = max(x1, x1_), max(y1, y1_)
    xi2, yi2 = min(x2, x2_), min(y2, y2_)
    
    inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)
    box1_area = (x2 - x1) * (y2 - y1)
    box2_area = (x2_ - x1_) * (y2_ - y1_)
    union_area = box1_area + box2_area - inter_area
    
    return inter_area / union_area if union_area > 0 else 0.0

def calculate_centroid(bbox: Tuple) -> Tuple[int, int]:
    """Calculate centroid from bbox"""
    return ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)

def euclidean_distance(p1: Tuple, p2: Tuple) -> float:
    """Euclidean distance between two points"""
    return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)

def predict_bbox(bbox_history: list, velocity_window: int = 5) -> Optional[Tuple]:
    """Predict next bbox based on movement history"""
    if len(bbox_history) < 2:
        return bbox_history[-1] if bbox_history else None
    
    recent = bbox_history[-velocity_window:]
    if len(recent) < 2:
        return bbox_history[-1]
    
    # Calculate average movement
    dx = sum(recent[i][0] - recent[i-1][0] for i in range(1, len(recent))) / (len(recent) - 1)
    dy = sum(recent[i][1] - recent[i-1][1] for i in range(1, len(recent))) / (len(recent) - 1)
    
    last = recent[-1]
    return (
        int(last[0] + dx), int(last[1] + dy),
        int(last[2] + dx), int(last[3] + dy)
    )
