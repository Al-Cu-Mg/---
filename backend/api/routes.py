"""API routes."""
import os
import sys

# CRITICAL: Set environment variable before any torch imports
os.environ['TORCH_LOAD_WEIGHTS_ONLY'] = 'false'

# Add backend to path for torch_patch import
_backend_dir = os.path.dirname(os.path.dirname(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# Import torch patch FIRST to apply monkey patch
try:
    import torch_patch  # noqa: F401
except ImportError:
    # Fallback: apply patch directly
    import torch
    _original_torch_load = torch.load
    def _patched_torch_load(f, map_location=None, pickle_module=None, 
                           weights_only=None, **kwargs):
        return _original_torch_load(f, map_location=map_location, 
                                   pickle_module=pickle_module,
                                   weights_only=False, **kwargs)
    torch.load = _patched_torch_load

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
import tempfile
import base64
import cv2
import numpy as np

from ..database.db import get_db, init_db
from ..database.models import Request, Detection
from ..services.image_processor import ImageProcessor
from ..services.video_processor import VideoProcessor
from ..services.camera_service import CameraService
from ..services.report_generator import ReportGenerator
from ..services.stream_processor import StreamProcessor
from .schemas import (
    ImageProcessResponse, VideoProcessResponse, CameraProcessResponse,
    RequestHistoryItem, StatisticsResponse,
    StreamProcessRequest, StreamProcessResponse,
)

router = APIRouter()

# Initialize services
image_processor = ImageProcessor()
video_processor = VideoProcessor()
camera_service = CameraService()
stream_processor = StreamProcessor()
report_generator = ReportGenerator()

# Initialize database on startup
init_db()


@router.post("/api/upload/image", response_model=ImageProcessResponse)
async def upload_image(
    file: UploadFile = File(...),
    enable_segmentation: bool = Query(False),
    db: Session = Depends(get_db)
):
    """Upload and process an image."""
    # Validate file type
    if not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Read file content
    contents = await file.read()
    
    # Create request record
    db_request = Request(
        request_type='image',
        filename=file.filename,
        status='processing'
    )
    db.add(db_request)
    db.commit()
    db.refresh(db_request)
    
    try:
        # Process image
        result = image_processor.process_image(contents, enable_segmentation)
        detection_results = result["results"]
        
        # Save detection to database
        db_detection = Detection(
            request_id=db_request.id,
            frame_number=0,
            ship_count=detection_results["ship_count"],
            detections_json=detection_results["detections"]
        )
        db.add(db_detection)
        
        # Update request
        db_request.status = 'completed'
        db_request.total_ships = detection_results["ship_count"]
        db_request.avg_confidence = detection_results["avg_confidence"]
        
        db.commit()
        
        # Save annotated image (optional)
        try:
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "results")
            os.makedirs(output_dir, exist_ok=True)
            output_path = os.path.join(output_dir, f"result_{db_request.id}.jpg")
            with open(output_path, 'wb') as f:
                f.write(result["annotated_image"])
        except Exception as e:
            print(f"Warning: Could not save annotated image: {e}")
        
        return ImageProcessResponse(
            ship_count=detection_results["ship_count"],
            detections=detection_results["detections"],
            avg_confidence=detection_results["avg_confidence"],
            image_shape=detection_results["image_shape"],
            request_id=db_request.id
        )
    except Exception as e:
        db_request.status = 'failed'
        db.commit()
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")


@router.post("/api/upload/video", response_model=VideoProcessResponse)
async def upload_video(
    file: UploadFile = File(...),
    enable_segmentation: bool = Query(False),
    frame_skip: int = Query(5, ge=1, le=30),
    db: Session = Depends(get_db)
):
    """Upload and process a video."""
    # Validate file type
    if not file.content_type.startswith('video/'):
        raise HTTPException(status_code=400, detail="File must be a video")
    
    # Read file content
    contents = await file.read()
    
    # Create request record
    db_request = Request(
        request_type='video',
        filename=file.filename,
        status='processing'
    )
    db.add(db_request)
    db.commit()
    db.refresh(db_request)
    
    try:
        # Save to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp_file:
            tmp_file.write(contents)
            tmp_path = tmp_file.name
        
        try:
            # Update video processor frame skip
            video_processor.frame_skip = frame_skip
            
            # Process video
            result = video_processor.process_video(tmp_path, enable_segmentation)
            
            # Save detections to database
            for frame_result in result["frame_results"]:
                db_detection = Detection(
                    request_id=db_request.id,
                    frame_number=frame_result["frame_number"],
                    ship_count=frame_result["ship_count"],
                    detections_json=frame_result["detections"]
                )
                db.add(db_detection)
            
            # Update request
            db_request.status = 'completed'
            db_request.total_ships = result["statistics"]["total_ships_detected"]
            db_request.avg_confidence = result["statistics"]["avg_confidence"]
            
            db.commit()
            
            return VideoProcessResponse(
                video_info=result["video_info"],
                statistics=result["statistics"],
                frame_results=result["frame_results"],
                request_id=db_request.id
            )
        finally:
            # Clean up temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        db_request.status = 'failed'
        db.commit()
        raise HTTPException(status_code=500, detail=f"Error processing video: {str(e)}")


@router.post("/api/process/camera")
async def process_camera_frame(
    frame_data: dict,
    enable_segmentation: bool = False,
    db: Session = Depends(get_db)
):
    """Process a frame from camera."""
    try:
        # Extract base64 image data
        image_data = frame_data.get("image")
        if not image_data:
            raise HTTPException(status_code=400, detail="No image data provided")
        
        # Process frame
        result = camera_service.process_frame_base64(image_data, enable_segmentation)
        detection_results = result["results"]
        
        # Optionally save to database
        if frame_data.get("save", False):
            db_request = Request(
                request_type='camera',
                filename=None,
                status='completed',
                total_ships=detection_results["ship_count"],
                avg_confidence=detection_results["avg_confidence"]
            )
            db.add(db_request)
            db.commit()
            db.refresh(db_request)
            
            db_detection = Detection(
                request_id=db_request.id,
                frame_number=0,
                ship_count=detection_results["ship_count"],
                detections_json=detection_results["detections"]
            )
            db.add(db_detection)
            db.commit()
        
        return CameraProcessResponse(
            ship_count=detection_results["ship_count"],
            detections=detection_results["detections"],
            avg_confidence=detection_results["avg_confidence"],
            frame_shape=detection_results["image_shape"],
            annotated_frame=result["annotated_frame"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing frame: {str(e)}")


@router.post("/api/process/stream", response_model=StreamProcessResponse)
async def process_stream(
    body: StreamProcessRequest,
    db: Session = Depends(get_db),
):
    """Process video stream from URL (YouTube, etc.)."""
    db_request = Request(
        request_type="stream",
        filename=body.url[:255] if body.url else None,
        status="processing",
    )
    db.add(db_request)
    db.commit()
    db.refresh(db_request)

    try:
        stream_processor.frame_skip = body.frame_skip or 5
        result = stream_processor.process_stream(
            url=body.url,
            duration_seconds=body.duration_seconds,
            enable_segmentation=body.enable_segmentation,
        )
    except Exception as e:
        db_request.status = "failed"
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))

    last_b64 = None
    if result.get("last_annotated_frame"):
        last_b64 = base64.b64encode(result["last_annotated_frame"]).decode("utf-8")

    db_request.status = "completed"
    db_request.total_ships = result["statistics"]["total_ships_detected"]
    db_request.avg_confidence = result["statistics"]["avg_confidence"]
    db_request.filename = (body.url or "")[:255]

    for fr in result.get("frame_results", [])[:50]:
        db.add(
            Detection(
                request_id=db_request.id,
                frame_number=fr["frame_number"],
                ship_count=fr["ship_count"],
                detections_json=fr["detections"],
            )
        )
    db.commit()

    # сохраняем скрины кадров с судами для отчёта
    highlights_raw = result.get("frame_highlights_raw") or []
    if highlights_raw:
        stream_results_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "data", "results", f"stream_{db_request.id}"
        )
        try:
            os.makedirs(stream_results_dir, exist_ok=True)
            for h in highlights_raw:
                fn = h.get("frame_number")
                img_bytes = h.get("image_bytes")
                if fn is not None and img_bytes:
                    path = os.path.join(stream_results_dir, f"frame_{fn}.jpg")
                    with open(path, "wb") as f:
                        f.write(img_bytes)
        except Exception as e:
            print(f"Warning: could not save stream highlight images: {e}")

    return StreamProcessResponse(
        url=result["url"],
        video_info=result["video_info"],
        statistics=result["statistics"],
        frame_results=result["frame_results"],
        frame_highlights=result.get("frame_highlights", []),
        last_annotated_frame=last_b64,
        last_detections=result.get("last_detections", []),
        request_id=db_request.id,
    )


@router.websocket("/ws/camera")
async def websocket_camera(websocket: WebSocket):
    """WebSocket endpoint for real-time camera processing."""
    await websocket.accept()
    
    try:
        while True:
            # Receive frame data
            data = await websocket.receive_json()
            frame_data = data.get("image")
            enable_segmentation = data.get("enable_segmentation", False)
            
            if frame_data:
                # Process frame
                result = camera_service.process_frame_base64(frame_data, enable_segmentation)
                
                # Send result back
                await websocket.send_json({
                    "ship_count": result["results"]["ship_count"],
                    "detections": result["results"]["detections"],
                    "avg_confidence": result["results"]["avg_confidence"],
                    "annotated_frame": result["annotated_frame"]
                })
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.close(code=1011, reason=str(e))


@router.get("/api/history", response_model=List[RequestHistoryItem])
async def get_history(
    limit: int = Query(50, ge=1, le=1000),
    request_type: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Get request history."""
    query = db.query(Request)
    
    if request_type:
        query = query.filter(Request.request_type == request_type)
    
    requests = query.order_by(Request.timestamp.desc()).limit(limit).all()
    return requests


@router.get("/api/stats", response_model=StatisticsResponse)
async def get_stats(db: Session = Depends(get_db)):
    """Get statistics."""
    requests = db.query(Request).all()
    
    total_requests = len(requests)
    total_ships = sum(r.total_ships for r in requests)
    avg_confidence = sum(r.avg_confidence for r in requests) / total_requests if total_requests > 0 else 0
    
    # Count by type
    requests_by_type = {}
    for req in requests:
        requests_by_type[req.request_type] = requests_by_type.get(req.request_type, 0) + 1
    
    # Recent requests
    recent_requests = db.query(Request).order_by(Request.timestamp.desc()).limit(10).all()
    
    return StatisticsResponse(
        total_requests=total_requests,
        total_ships_detected=total_ships,
        avg_confidence=avg_confidence,
        requests_by_type=requests_by_type,
        recent_requests=recent_requests
    )


@router.get("/api/report/pdf")
async def generate_pdf_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Generate PDF report."""
    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None
    
    filepath = report_generator.generate_pdf_report(db, start, end)
    return FileResponse(filepath, media_type='application/pdf', filename=os.path.basename(filepath))


@router.get("/api/report/excel")
async def generate_excel_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Generate Excel report."""
    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None
    
    filepath = report_generator.generate_excel_report(db, start, end)
    return FileResponse(filepath, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 
                       filename=os.path.basename(filepath))
