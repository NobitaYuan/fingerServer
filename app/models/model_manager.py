"""Model manager for gesture recognizer with thread-local storage."""

import threading
from threading import local
from typing import Optional

import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# Thread-local storage for MediaPipe recognizers
_thread_local = local()


def get_recognizer(model_path: str) -> vision.GestureRecognizer:
    """
    Get or create a GestureRecognizer instance for the current thread.

    MediaPipe's GestureRecognizer is not thread-safe, so each thread needs
    its own instance. This function uses thread-local storage to ensure
    each thread gets its own recognizer instance.

    Args:
        model_path: Path to the gesture_recognizer.task model file

    Returns:
        A GestureRecognizer instance for the current thread
    """
    if not hasattr(_thread_local, 'recognizer'):
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.GestureRecognizerOptions(base_options=base_options)
        _thread_local.recognizer = vision.GestureRecognizer.create_from_options(options)
    return _thread_local.recognizer


def cleanup_recognizer() -> None:
    """Clean up the recognizer for the current thread."""
    if hasattr(_thread_local, 'recognizer'):
        delattr(_thread_local, 'recognizer')
