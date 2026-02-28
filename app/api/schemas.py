"""Pydantic schemas for request and response validation."""

from typing import Optional, List
from pydantic import BaseModel, Field


class GestureInfo(BaseModel):
    """Gesture recognition result."""
    category_name: str = Field(..., description="Gesture category name (e.g., 'Thumbs_Up')")
    score: float = Field(..., ge=0, le=1, description="Confidence score (0-1)")
    category_index: Optional[int] = Field(None, description="Category index (not provided by MediaPipe)")
    handedness: Optional[str] = Field(None, description="Left or Right hand")


class HandLandmark(BaseModel):
    """Single hand landmark point."""
    x: float = Field(..., description="X coordinate (normalized, typically 0-1)")
    y: float = Field(..., description="Y coordinate (normalized, typically 0-1)")
    z: float = Field(..., description="Z coordinate (depth)")


class GestureRecognitionResponse(BaseModel):
    """Response for gesture recognition."""
    success: bool = Field(..., description="Whether recognition was successful")
    data: Optional[dict] = Field(None, description="Recognition result data")
    error: Optional[str] = Field(None, description="Error message if failed")


class WebSocketFrameRequest(BaseModel):
    """WebSocket frame request from client."""
    frame: str = Field(..., description="Base64 encoded image frame")
    frame_id: Optional[int] = Field(None, description="Frame identifier")
    timestamp: Optional[int] = Field(None, description="Unix timestamp")


class WebSocketFrameResponse(BaseModel):
    """WebSocket frame response to client."""
    frame_id: Optional[int] = Field(None, description="Frame identifier from request")
    timestamp: Optional[int] = Field(None, description="Timestamp from request")
    inference_time_ms: float = Field(..., description="Inference time in milliseconds")
    gestures: List[GestureInfo] = Field(default_factory=list, description="Recognized gestures")
    hand_landmarks: List[HandLandmark] = Field(default_factory=list, description="Hand landmark points")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status")
    is_model_loaded: bool = Field(..., description="Whether the model is loaded")
    version: str = Field(..., description="Service version")


class GestureListResponse(BaseModel):
    """Response listing supported gestures."""
    gestures: List[dict] = Field(..., description="List of supported gestures")


# Supported gestures with emoji representations
SUPPORTED_GESTURES = [
    {"name": "Thumbs_Up", "emoji": "👍"},
    {"name": "Thumbs_Down", "emoji": "👎"},
    {"name": "Victory", "emoji": "✌️"},
    {"name": "Pointing_Up", "emoji": "☝️"},
    {"name": "Closed_Fist", "emoji": "✊"},
    {"name": "Open_Palm", "emoji": "👋"},
    {"name": "ILoveYou", "emoji": "🤟"},
    # 手指计数手势
    {"name": "One_Finger", "emoji": "☝️"},
    {"name": "Two_Fingers", "emoji": "✌️"},
    {"name": "Three_Fingers", "emoji": "🤟"},
    {"name": "Four_Fingers", "emoji": "🖖"},
    {"name": "Five_Fingers", "emoji": "🖐️"},
    {"name": "Thumb_Only", "emoji": "👍"},
]
