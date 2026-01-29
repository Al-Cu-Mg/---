"""Pydantic schemas for API requests and responses."""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime


class DetectionBBox(BaseModel):
    """Bounding box schema."""
    x1: float
    y1: float
    x2: float
    y2: float
    width: float
    height: float


class DetectionResult(BaseModel):
    """Single detection result schema."""
    class_id: int
    class_name: str
    confidence: float
    bbox: DetectionBBox


class ImageProcessResponse(BaseModel):
    """Response schema for image processing."""
    ship_count: int
    detections: List[DetectionResult]
    avg_confidence: float
    image_shape: List[int]
    request_id: Optional[int] = None


class VideoProcessResponse(BaseModel):
    """Response schema for video processing."""
    video_info: Dict[str, Any]
    statistics: Dict[str, Any]
    frame_results: List[Dict[str, Any]]
    request_id: Optional[int] = None


class CameraProcessResponse(BaseModel):
    """Response schema for camera frame processing."""
    ship_count: int
    detections: List[DetectionResult]
    avg_confidence: float
    frame_shape: List[int]
    annotated_frame: str  # Base64 encoded


class StreamProcessRequest(BaseModel):
    """Request schema for stream processing."""
    url: str
    duration_seconds: Optional[int] = 60
    frame_skip: Optional[int] = 5
    enable_segmentation: Optional[bool] = False


class FrameHighlight(BaseModel):
    """One frame with detected ships for report/gallery."""
    frame_number: int
    timestamp_sec: float
    time_formatted: str
    ship_count: int
    image_base64: Optional[str] = None
    detections: List[Dict[str, Any]] = []


class StreamProcessResponse(BaseModel):
    """Response schema for stream processing."""
    url: str
    video_info: Dict[str, Any]
    statistics: Dict[str, Any]
    frame_results: List[Dict[str, Any]]
    frame_highlights: List[Dict[str, Any]] = []  # кадры с судами: скрин + тайминг
    last_annotated_frame: Optional[str] = None  # Base64
    last_detections: List[Dict[str, Any]] = []
    request_id: Optional[int] = None


class RequestHistoryItem(BaseModel):
    """Schema for request history item."""
    id: int
    timestamp: datetime
    request_type: str
    filename: Optional[str]
    status: str
    total_ships: int
    avg_confidence: float

    class Config:
        from_attributes = True


class StatisticsResponse(BaseModel):
    """Response schema for statistics."""
    total_requests: int
    total_ships_detected: int
    avg_confidence: float
    requests_by_type: Dict[str, int]
    recent_requests: List[RequestHistoryItem]
