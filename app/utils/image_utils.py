"""Image processing utilities."""

import base64
import cv2
import numpy as np


def decode_image_bytes(image_bytes: bytes) -> np.ndarray:
    """
    Decode bytes to an OpenCV image in RGB format.

    Args:
        image_bytes: Image data as bytes

    Returns:
        Image as numpy array in RGB format

    Raises:
        ValueError: If the image cannot be decoded
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Failed to decode image")

    # Convert BGR to RGB (MediaPipe expects RGB)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def base64_to_image(base64_string: str) -> np.ndarray:
    """
    Convert a base64 string to an OpenCV image.

    Args:
        base64_string: Base64 encoded image string, optionally with data URL prefix

    Returns:
        Image as numpy array in RGB format

    Raises:
        ValueError: If the base64 string cannot be decoded
    """
    # Remove data URL prefix if present (e.g., "data:image/jpeg;base64,")
    if ',' in base64_string:
        base64_string = base64_string.split(',', 1)[1]

    try:
        image_bytes = base64.b64decode(base64_string)
        return decode_image_bytes(image_bytes)
    except Exception as e:
        raise ValueError(f"Failed to decode base64 string: {e}")


def image_to_base64(image: np.ndarray, format: str = '.jpg') -> str:
    """
    Convert an OpenCV image to a base64 string.

    Args:
        image: Image as numpy array
        format: Image format (e.g., '.jpg', '.png')

    Returns:
        Base64 encoded image string
    """
    _, buffer = cv2.imencode(format, image)
    return base64.b64encode(buffer).decode('utf-8')
