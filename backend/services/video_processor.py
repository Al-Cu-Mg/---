"""Video processing service."""
import os
# Set environment variable before importing models
os.environ.setdefault('TORCH_LOAD_WEIGHTS_ONLY', 'false')

import cv2
import numpy as np
from typing import Dict, List, Optional
from ..models.yolo_detector import YOLODetector
from ..models.yolo_segmenter import YOLOSegmenter


class VideoProcessor:
    """Service for processing videos."""
    
    def __init__(self, frame_skip: int = 5, enable_segmentation: bool = False):
        """
        Initialize video processor.
        
        Args:
            frame_skip: Process every Nth frame (1 = all frames, 5 = every 5th frame)
            enable_segmentation: Whether to enable segmentation mode
        """
        self.detector = YOLODetector()
        self.segmenter = YOLOSegmenter() if enable_segmentation else None
        self.frame_skip = frame_skip
        self.enable_segmentation = enable_segmentation
    
    def process_video(self, video_path: str, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process a video file and detect ships in frames.
        
        Args:
            video_path: Path to video file
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with aggregated results
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError(f"Could not open video file: {video_path}")
        
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        use_segmentation = enable_segmentation if enable_segmentation is not None else self.enable_segmentation
        
        frame_results = []
        total_ships = 0
        frame_number = 0
        processed_frames = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every Nth frame
            if frame_number % self.frame_skip == 0:
                if use_segmentation and self.segmenter:
                    results = self.segmenter.segment(frame)
                else:
                    results = self.detector.detect(frame)
                
                frame_result = {
                    "frame_number": frame_number,
                    "timestamp": frame_number / fps if fps > 0 else 0,
                    "ship_count": results["ship_count"],
                    "detections": results["detections"],
                    "avg_confidence": results["avg_confidence"]
                }
                frame_results.append(frame_result)
                total_ships += results["ship_count"]
                processed_frames += 1
            
            frame_number += 1
        
        cap.release()
        
        # Calculate aggregate statistics
        avg_confidence = 0.0
        if frame_results:
            all_confidences = []
            for fr in frame_results:
                if fr["detections"]:
                    all_confidences.extend([d["confidence"] for d in fr["detections"]])
            if all_confidences:
                avg_confidence = sum(all_confidences) / len(all_confidences)
        
        max_ships_in_frame = max([fr["ship_count"] for fr in frame_results], default=0)
        avg_ships_per_frame = total_ships / processed_frames if processed_frames > 0 else 0
        
        return {
            "video_info": {
                "total_frames": frame_count,
                "processed_frames": processed_frames,
                "fps": fps,
                "duration": frame_count / fps if fps > 0 else 0,
                "resolution": {"width": width, "height": height}
            },
            "statistics": {
                "total_ships_detected": total_ships,
                "max_ships_in_frame": max_ships_in_frame,
                "avg_ships_per_frame": round(avg_ships_per_frame, 2),
                "avg_confidence": round(avg_confidence, 4)
            },
            "frame_results": frame_results
        }
    
    def process_video_bytes(self, video_bytes: bytes, temp_path: str, enable_segmentation: Optional[bool] = None) -> Dict:
        """
        Process video from bytes (save to temp file first).
        
        Args:
            video_bytes: Video file bytes
            temp_path: Temporary file path to save video
            enable_segmentation: Override segmentation setting
            
        Returns:
            Dictionary with aggregated results
        """
        # Save bytes to temporary file
        with open(temp_path, 'wb') as f:
            f.write(video_bytes)
        
        try:
            return self.process_video(temp_path, enable_segmentation)
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
