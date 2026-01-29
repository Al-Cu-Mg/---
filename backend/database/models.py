"""SQLAlchemy database models."""
from sqlalchemy import Column, Integer, String, DateTime, Float, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .db import Base


class Request(Base):
    """Model for storing request history."""
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    request_type = Column(String(50), nullable=False)  # 'image', 'video', 'camera'
    filename = Column(String(255), nullable=True)
    status = Column(String(50), default='pending')  # 'pending', 'processing', 'completed', 'failed'
    total_ships = Column(Integer, default=0)
    avg_confidence = Column(Float, default=0.0)
    
    # Relationships
    detections = relationship("Detection", back_populates="request", cascade="all, delete-orphan")


class Detection(Base):
    """Model for storing detection results."""
    __tablename__ = "detections"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id"), nullable=False)
    frame_number = Column(Integer, default=0)  # For video: frame number, for image: 0
    ship_count = Column(Integer, default=0)
    detections_json = Column(JSON, nullable=False)  # Full detection data
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    request = relationship("Request", back_populates="detections")


class Statistics(Base):
    """Model for aggregated statistics."""
    __tablename__ = "statistics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    total_requests = Column(Integer, default=0)
    total_ships_detected = Column(Integer, default=0)
    avg_confidence = Column(Float, default=0.0)
    request_types = Column(JSON, default={})  # {'image': count, 'video': count, 'camera': count}
