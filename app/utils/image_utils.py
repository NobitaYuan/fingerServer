"""Image processing utilities."""

import base64
import cv2
import numpy as np


def decode_image_bytes(image_bytes: bytes, max_size: int = 1280) -> np.ndarray:
    """
    Decode bytes to an OpenCV image in RGB format.

    如果图片尺寸超过 max_size，会按比例缩放到 max_size。
    这可以防止处理过大的图片，提高性能。

    Args:
        image_bytes: Image data as bytes
        max_size: Maximum allowed image dimension (width or height), default 1280

    Returns:
        Image as numpy array in RGB format

    Raises:
        ValueError: If the image cannot be decoded
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Failed to decode image")

    # 检查尺寸并缩放（如果需要）
    height, width = image.shape[:2]
    max_dim = max(height, width)
    if max_dim > max_size:
        scale = max_size / max_dim
        new_width = int(width * scale)
        new_height = int(height * scale)
        # 使用 INTER_AREA 进行缩小（质量更好）
        image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)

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
