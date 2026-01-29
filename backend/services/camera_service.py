"""Camera service for real-time processing."""
import os
# Set environment variable before importing models
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')

import cv2
import numpy as np
from typing import Dict, Optional
from ..models.yolo_detector import YOLODetector
from ..models.yolo_segmenter import YOLOSegmenter
import base64


class CameraService:
    """Service for processing camera frames."""
    
    def __init__(self, enable_segmentation: bool = False):
        """
        Initialize camera service.
        
        Args:
            enable_segmentation: Whether to enable segmentation mode
        """
        self.detector = YOLODetector()
        self.segmenter = YOLOSegmenter() if enable_segmentation else None
        self.enable_segmentation = enable_segmentation
    
    def process_frame(self, frame: np.ndarray, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process a single camera frame.
        
        Args:
            frame: Camera frame as numpy array (BGR format)
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with detection results and annotated frame
        """
        use_segmentation = enable_segmentation if enable_segmentation is not None else self.enable_segmentation
        
        if use_segmentation and self.segmenter:
            results = self.segmenter.segment(frame)
            annotated_frame = self.segmenter.draw_segmentation(frame, results["detections"])
        else:
            results = self.detector.detect(frame)
            annotated_frame = self.detector.draw_detections(frame, results["detections"])
        
        # Encode frame to base64 for transmission
        _, buffer = cv2.imencode('.jpg', annotated_frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frame_base64 = base64.b64encode(buffer).decode('utf-8')
        
        return {
            "results": results,
            "annotated_frame": frame_base64,
            "frame_shape": frame.shape[:2]
        }
    
    def process_frame_base64(self, frame_base64: str, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process a frame received as base64 string.
        
        Args:
            frame_base64: Base64 encoded image string
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with detection results and annotated frame
        """
        # Decode base64 to numpy array
        image_data = base64.b64decode(frame_base64.split(',')[1] if ',' in frame_base64 else frame_base64)
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            raise ValueError("Could not decode frame")
        
        return self.process_frame(frame, enable_segmentation)
