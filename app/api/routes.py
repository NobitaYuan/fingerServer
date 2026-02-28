"""HTTP API routes."""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import Optional
import base64

from app.services.gesture_service import GestureService
from app.services.video_processor import build_response
from app.api.schemas import (
    GestureRecognitionResponse,
    HealthResponse,
    GestureListResponse,
    SUPPORTED_GESTURES
)
from app.config import settings
from app.models.model_manager import get_recognizer

# Create router
router = APIRouter(prefix="/api/v1", tags=["API"])

# Global gesture service (will be initialized in main.py)
_gesture_service: Optional[GestureService] = None


def get_gesture_service() -> GestureService:
    """Get or create the gesture service instance."""
    global _gesture_service
    if _gesture_service is None:
        _gesture_service = GestureService(model_path=settings.MODEL_PATH)
    return _gesture_service


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.

    Returns the service status and whether the model is loaded.
    """
    # Try to get a recognizer to verify the model is available
    is_model_loaded = False
    try:
        recognizer = get_recognizer(settings.MODEL_PATH)
        is_model_loaded = recognizer is not None
    except Exception:
        pass

    return HealthResponse(
        status="healthy" if is_model_loaded else "unhealthy",
        is_model_loaded=is_model_loaded,
        version="1.0.0"
    )


@router.get("/gestures", response_model=GestureListResponse)
async def list_gestures():
    """
    Get list of supported gestures.

    Returns all gesture types that can be recognized.
    """
    return GestureListResponse(gestures=SUPPORTED_GESTURES)


@router.post("/gesture/recognize", response_model=GestureRecognitionResponse)
async def recognize_gesture(
    file: Optional[UploadFile] = File(None),
    image_base64: Optional[str] = Form(None),
    return_landmarks: bool = Form(True)
):
    """
    Recognize gestures from a single image.

    This endpoint supports two input methods:
    1. Upload an image file (multipart/form-data)
    2. Send base64 encoded image string (form field)

    Args:
        file: Image file upload (optional)
        image_base64: Base64 encoded image string (optional)
        return_landmarks: Whether to return hand landmark points (default: true)

    Returns:
        Gesture recognition results including gesture type, confidence, and landmarks
    """
    # Validate input
    if file is None and image_base64 is None:
        raise HTTPException(
            status_code=400,
            detail="Either 'file' or 'image_base64' must be provided"
        )

    if file is not None and image_base64 is not None:
        raise HTTPException(
            status_code=400,
            detail="Only one of 'file' or 'image_base64' should be provided"
        )

    service = get_gesture_service()

    try:
        if file is not None:
            # Read uploaded file
            image_bytes = await file.read()
            gestures, hand_landmarks, inference_time = service.recognize_from_bytes(
                image_bytes,
                return_landmarks=return_landmarks
            )
        else:
            # Use base64 input
            gestures, hand_landmarks, inference_time = service.recognize_from_base64(
                image_base64,
                return_landmarks=return_landmarks
            )

        # Build response
        data = {
            "inference_time_ms": round(inference_time, 2),
            "gestures": [
                {
                    "category_name": g.category_name,
                    "score": g.score,
                    "category_index": g.category_index,
                    "handedness": g.handedness
                }
                for g in gestures
            ]
        }

        if return_landmarks:
            data["hand_landmarks"] = [
                {"x": lm.x, "y": lm.y, "z": lm.z}
                for lm in hand_landmarks
            ]

        return GestureRecognitionResponse(success=True, data=data)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recognition failed: {str(e)}")
