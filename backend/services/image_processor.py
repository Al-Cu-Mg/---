"""Image processing service."""
import os
# Set environment variable before importing models
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')

import cv2
import numpy as np
from PIL import Image
import io
from typing import Dict, Optional
from ..models.yolo_detector import YOLODetector
from ..models.yolo_segmenter import YOLOSegmenter


class ImageProcessor:
    """Service for processing images."""
    
    def __init__(self, enable_segmentation: bool = False):
        """
        Initialize image processor.
        
        Args:
            enable_segmentation: Whether to enable segmentation mode
        """
        self.detector = YOLODetector()
        self.segmenter = YOLOSegmenter() if enable_segmentation else None
        self.enable_segmentation = enable_segmentation
    
    def process_image(self, image_bytes: bytes, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process an image and detect ships.
        
        Args:
            image_bytes: Image file bytes
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with detection results and processed image
        """
        # Convert bytes to numpy array
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise ValueError("Could not decode image")
        
        # Process with detection or segmentation
        use_segmentation = enable_segmentation if enable_segmentation is not None else self.enable_segmentation
        
        if use_segmentation and self.segmenter:
            results = self.segmenter.segment(image)
            annotated_image = self.segmenter.draw_segmentation(image, results["detections"])
        else:
            results = self.detector.detect(image)
            annotated_image = self.detector.draw_detections(image, results["detections"])
        
        # Encode annotated image to bytes
        _, buffer = cv2.imencode('.jpg', annotated_image)
        annotated_image_bytes = buffer.tobytes()
        
        return {
            "results": results,
            "annotated_image": annotated_image_bytes,
            "original_shape": image.shape[:2]
        }
    
    def process_image_file(self, file_path: str, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process an image from file path.
        
        Args:
            file_path: Path to image file
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with detection results and processed image
        """
        with open(file_path, 'rb') as f:
            image_bytes = f.read()
        return self.process_image(image_bytes, enable_segmentation)
