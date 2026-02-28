"""Gesture recognition service."""

import time
from typing import Optional, Tuple

import mediapipe as mp
from mediapipe.tasks.python import vision

from app.models.model_manager import get_recognizer
from app.utils.image_utils import decode_image_bytes, base64_to_image
from app.api.schemas import GestureInfo, HandLandmark
from app.utils.finger_counter import FingerCounter


class GestureService:
    """Service for gesture recognition using MediaPipe."""

    def __init__(self, model_path: str):
        """
        Initialize the gesture service.

        Args:
            model_path: Path to the gesture_recognizer.task model file
        """
        self.model_path = model_path

    def recognize_from_bytes(
        self,
        image_bytes: bytes,
        return_landmarks: bool = True
    ) -> Tuple[list, list, float]:
        """
        Recognize gestures from image bytes.

        Args:
            image_bytes: Image data as bytes
            return_landmarks: Whether to return hand landmarks

        Returns:
            Tuple of (gestures list, landmarks list, inference time in ms)

        Raises:
            ValueError: If image cannot be decoded or recognition fails
        """
        start_time = time.time()

        # Decode image
        image_np = decode_image_bytes(image_bytes)

        # Convert to MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_np)

        # Get recognizer for current thread and perform recognition
        recognizer = get_recognizer(self.model_path)
        recognition_result = recognizer.recognize(mp_image)

        # Calculate inference time
        inference_time_ms = (time.time() - start_time) * 1000

        # Parse results
        gestures = []
        hand_landmarks = []

        # 提取手部关键点
        if recognition_result.hand_landmarks:
            for landmark in recognition_result.hand_landmarks[0]:
                hand_landmarks.append(HandLandmark(
                    x=landmark.x,
                    y=landmark.y,
                    z=landmark.z
                ))

        # 尝试使用 MediaPipe 手势识别
        if recognition_result.gestures:
            top_gesture = recognition_result.gestures[0][0]
            handedness = None
            if recognition_result.handedness:
                handedness = recognition_result.handedness[0][0].category_name

            gestures.append(GestureInfo(
                category_name=top_gesture.category_name,
                score=top_gesture.score,
                category_index=None,  # MediaPipe Category doesn't provide category_index
                handedness=handedness
            ))

        # 如果有关键点但没有识别出手势，或者作为补充，使用手指计数
        if hand_landmarks and (not gestures or True):  # 总是添加手指计数作为补充
            finger_gesture_name = FingerCounter.get_gesture_name(hand_landmarks)

            # 添加手指计数手势（置信度基于手指伸出的确定性）
            gestures.append(GestureInfo(
                category_name=finger_gesture_name,
                score=0.9,  # 基于规则的识别，置信度较高
                category_index=None,
                handedness=recognition_result.handedness[0][0].category_name if recognition_result.handedness else None
            ))

        # 如果不需要返回关键点，清空列表
        if not return_landmarks:
            hand_landmarks = []

        return gestures, hand_landmarks, inference_time_ms

    def recognize_from_base64(
        self,
        image_base64: str,
        return_landmarks: bool = True
    ) -> Tuple[list, list, float]:
        """
        Recognize gestures from base64 encoded image.

        优化版本：直接从 base64 解码为 numpy array 进行识别，
        避免不必要的重新编码（base64 → numpy → jpeg → bytes → numpy）

        Args:
            image_base64: Base64 encoded image string
            return_landmarks: Whether to return hand landmarks

        Returns:
            Tuple of (gestures list, landmarks list, inference time in ms)

        Raises:
            ValueError: If image cannot be decoded or recognition fails
        """
        start_time = time.time()

        # 直接从 base64 解码为 numpy array
        image_np = base64_to_image(image_base64)

        # Convert to MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_np)

        # Get recognizer for current thread and perform recognition
        recognizer = get_recognizer(self.model_path)
        recognition_result = recognizer.recognize(mp_image)

        # Calculate inference time
        inference_time_ms = (time.time() - start_time) * 1000

        # Parse results (与 recognize_from_bytes 相同的逻辑)
        gestures = []
        hand_landmarks = []

        # 提取手部关键点
        if recognition_result.hand_landmarks:
            for landmark in recognition_result.hand_landmarks[0]:
                hand_landmarks.append(HandLandmark(
                    x=landmark.x,
                    y=landmark.y,
                    z=landmark.z
                ))

        # 尝试使用 MediaPipe 手势识别
        if recognition_result.gestures:
            top_gesture = recognition_result.gestures[0][0]
            handedness = None
            if recognition_result.handedness:
                handedness = recognition_result.handedness[0][0].category_name

            gestures.append(GestureInfo(
                category_name=top_gesture.category_name,
                score=top_gesture.score,
                category_index=None,
                handedness=handedness
            ))

        # 如果有关键点但没有识别出手势，或者作为补充，使用手指计数
        if hand_landmarks and (not gestures or True):
            finger_gesture_name = FingerCounter.get_gesture_name(hand_landmarks)

            gestures.append(GestureInfo(
                category_name=finger_gesture_name,
                score=0.9,
                category_index=None,
                handedness=recognition_result.handedness[0][0].category_name if recognition_result.handedness else None
            ))

        # 如果不需要返回关键点，清空列表
        if not return_landmarks:
            hand_landmarks = []

        return gestures, hand_landmarks, inference_time_ms
