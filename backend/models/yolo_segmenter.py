"""YOLO model for ship segmentation."""
from ultralytics import YOLO
import numpy as np
from typing import List, Dict, Tuple
import cv2
import os

# Ensure weights_only is disabled for YOLO model loading
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')


class YOLOSegmenter:
    """YOLO segmenter for ship segmentation."""
    
    def __init__(self, model_path: str = "yolov8n-seg.pt", conf_threshold: float = 0.25):
        """
        Initialize YOLO segmenter.
        
        Args:
            model_path: Path to YOLO segmentation model file
            conf_threshold: Confidence threshold for detections
        """
        # YOLO will handle model loading with proper settings
        self.model = YOLO(model_path)
        self.conf_threshold = conf_threshold
        self.class_names = self.model.names
        self.ship_class_id = None
        
        # Find ship/boat class IDs
        for class_id, class_name in self.class_names.items():
            if 'boat' in class_name.lower() or 'ship' in class_name.lower():
                self.ship_class_id = class_id
                break
        
        if self.ship_class_id is None:
            self.ship_class_id = 8  # 'boat' in COCO dataset
    
    def segment(self, image: np.ndarray) -> Dict:
        """
        Perform segmentation on an image.
        
        Args:
            image: Input image as numpy array (BGR format)
            
        Returns:
            Dictionary with segmentation results
        """
        # Run inference
        results = self.model(image, conf=self.conf_threshold, verbose=False)
        
        detections = []
        ship_count = 0
        
        if len(results) > 0:
            result = results[0]
            
            if result.boxes is not None and result.masks is not None:
                boxes = result.boxes
                masks = result.masks
                
                for i in range(len(boxes)):
                    class_id = int(boxes.cls[i])
                    conf = float(boxes.conf[i])
                    
                    if class_id == self.ship_class_id or 'boat' in self.class_names.get(class_id, '').lower():
                        x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy()
                        
                        # Get mask
                        mask = masks.data[i].cpu().numpy()
                        mask_resized = cv2.resize(mask, (image.shape[1], image.shape[0]))
                        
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
                            },
                            "mask": mask_resized.tolist()  # Convert to list for JSON serialization
                        }
                        detections.append(detection)
                        ship_count += 1
        
        avg_confidence = 0.0
        if detections:
            avg_confidence = sum(d["confidence"] for d in detections) / len(detections)
        
        return {
            "ship_count": ship_count,
            "detections": detections,
            "avg_confidence": round(avg_confidence, 4),
            "image_shape": image.shape[:2]
        }
    
    def draw_segmentation(self, image: np.ndarray, detections: List[Dict], alpha: float = 0.5) -> np.ndarray:
        """
        Draw segmentation masks on image.
        
        Args:
            image: Input image
            detections: List of detection dictionaries with masks
            alpha: Transparency for masks
            
        Returns:
            Image with drawn segmentation masks
        """
        result_image = image.copy()
        overlay = image.copy()
        
        colors = [
            (0, 255, 0),    # Green
            (255, 0, 0),    # Blue
            (0, 0, 255),    # Red
            (255, 255, 0),  # Cyan
            (255, 0, 255),  # Magenta
            (0, 255, 255),  # Yellow
        ]
        
        for idx, detection in enumerate(detections):
            bbox = detection["bbox"]
            x1, y1, x2, y2 = int(bbox["x1"]), int(bbox["y1"]), int(bbox["x2"]), int(bbox["y2"])
            conf = detection["confidence"]
            class_name = detection["class_name"]
            color = colors[idx % len(colors)]
            
            # Draw mask if available
            if "mask" in detection:
                mask = np.array(detection["mask"], dtype=np.float32)
                mask_binary = (mask > 0.5).astype(np.uint8)
                
                # Create colored mask
                colored_mask = np.zeros_like(overlay)
                colored_mask[mask_binary > 0] = color
                
                # Blend mask with image
                overlay = cv2.addWeighted(overlay, 1 - alpha, colored_mask, alpha, 0)
            
            # Draw bounding box
            cv2.rectangle(overlay, (x1, y1), (x2, y2), color, 2)
            
            # Draw label
            label = f"{class_name}: {conf:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
            cv2.rectangle(overlay, (x1, y1 - label_size[1] - 10), 
                         (x1 + label_size[0], y1), color, -1)
            cv2.putText(overlay, label, (x1, y1 - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        result_image = overlay
        return result_image
