"""Video stream processing utilities for WebSocket connections."""

import time
from typing import Any, Dict

from app.api.schemas import WebSocketFrameResponse, GestureInfo, HandLandmark


def build_response(
    gestures: list,
    hand_landmarks: list,
    inference_time_ms: float,
    request: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Build a WebSocket response from recognition results.

    Args:
        gestures: List of GestureInfo objects
        hand_landmarks: List of HandLandmark objects
        inference_time_ms: Inference time in milliseconds
        request: Original request from client

    Returns:
        Dictionary response ready to send as JSON
    """
    response = {
        "frame_id": request.get('frame_id'),
        "timestamp": request.get('timestamp'),
        "inference_time_ms": round(inference_time_ms, 2),
        "gestures": [],
        "hand_landmarks": []
    }

    # Convert GestureInfo objects to dicts
    for gesture in gestures:
        if isinstance(gesture, GestureInfo):
            response["gestures"].append({
                "category_name": gesture.category_name,
                "score": gesture.score,
                "category_index": gesture.category_index,
                "handedness": gesture.handedness
            })
        else:
            # If it's already a dict
            response["gestures"].append(gesture)

    # Convert HandLandmark objects to dicts
    for landmark in hand_landmarks:
        if isinstance(landmark, HandLandmark):
            response["hand_landmarks"].append({
                "x": landmark.x,
                "y": landmark.y,
                "z": landmark.z
            })
        else:
            # If it's already a dict
            response["hand_landmarks"].append(landmark)

    return response


def validate_frame_request(request: Dict[str, Any]) -> bool:
    """
    Validate a WebSocket frame request.

    Args:
        request: Request dictionary to validate

    Returns:
        True if valid, False otherwise
    """
    if not isinstance(request, dict):
        return False

    if "frame" not in request:
        return False

    if not isinstance(request["frame"], str) or len(request["frame"]) == 0:
        return False

    return True
