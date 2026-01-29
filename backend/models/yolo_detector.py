"""YOLO model for ship detection."""
from ultralytics import YOLO
import numpy as np
from typing import List, Dict, Tuple
import cv2
import os

# Ensure weights_only is disabled for YOLO model loading
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')


class YOLODetector:
    """YOLO detector for ship detection."""
    
    def __init__(self, model_path: str = "yolov8n.pt", conf_threshold: float = 0.25):
        """
        Initialize YOLO detector.
        
        Args:
            model_path: Path to YOLO model file
            conf_threshold: Confidence threshold for detections
        """
        # YOLO will handle model loading with proper settings
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        # COCO class names - 'boat' is class 8
        self.class_names = self.model.names
        self.ship_class_id = None
        
        # Find ship/boat class IDs
        for class_id, class_name in self.class_names.items():
            if 'boat' in class_name.lower() or 'ship' in class_name.lower():
                self.ship_class_id = class_id
                break
        
        # If not found, use boat (class 8 in COCO)
        if self.ship_class_id is None:
            self.ship_class_id = 8  # 'boat' in COCO dataset
    
    def detect(self, image: np.ndarray) -> Dict:
        """
        Detect ships in an image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            Dictionary with detection results
        """
        # Run inference
        results = self.model(image, conf=self.conf_threshold, verbose=False)
        
        detections = []
        ship_count = 0
        
        if len(results) > 0:
            result = results[0]
            
            # Filter for ship/boat detections
            if result.boxes is not None:
                boxes = result.boxes
                for i in range(len(boxes)):
                    class_id = int(boxes.cls[i])
                    conf = float(boxes.conf[i])
                    
                    # Check if it's a ship/boat
                    if class_id == self.ship_class_id or 'boat' in self.class_names.get(class_id, '').lower():
                        x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy()
                        
                        detection = {
                            "class_id": class_id,
                            "class_name": self.class_names.get(class_id, "unknown"),
                            "confidence": round(conf, 4),
                            "bbox": {
                                "x1": float(x1),
                                "y1": float(y1),
                                "x2": float(x2),
                                "y2": float(y2),
                                "width": float(x2 - x1),
                                "height": float(y2 - y1)
                            }
                        }
                        detections.append(detection)
                        ship_count += 1
        
        # Calculate average confidence
        avg_confidence = 0.0
        if detections:
            avg_confidence = sum(d["confidence"] for d in detections) / len(detections)
        
        return {
            "ship_count": ship_count,
            "detections": detections,
            "avg_confidence": round(avg_confidence, 4),
            "image_shape": image.shape[:2]
        }
    
    def draw_detections(self, image: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Draw bounding boxes on image.
        
        Args:
            image: Input image
            detections: List of detection dictionaries
            
        Returns:
            Image with drawn bounding boxes
        """
        result_image = image.copy()
        
        for detection in detections:
            bbox = detection["bbox"]
            x1, y1, x2, y2 = int(bbox["x1"]), int(bbox["y1"]), int(bbox["x2"]), int(bbox["y2"])
            conf = detection["confidence"]
            class_name = detection["class_name"]
            
            # Draw bounding box
            color = (0, 255, 0)  # Green
            cv2.rectangle(result_image, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{class_name}: {conf:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
            cv2.rectangle(result_image, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), color, -1)
            cv2.putText(result_image, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
        
        return result_image
