"""FastAPI application for gesture recognition."""

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import base64

from app.config import settings
from app.utils.logger import logger
from app.api.routes import router as api_router
from app.services.gesture_service import GestureService
from app.services.video_processor import build_response, validate_frame_request
from app.api.schemas import SUPPORTED_GESTURES


# Global gesture service instance
gesture_service: GestureService = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    global gesture_service
    logger.info("Starting gesture recognition service...")
    logger.info(f"Loading model from: {settings.MODEL_PATH}")
    gesture_service = GestureService(model_path=settings.MODEL_PATH)
    logger.info("Model loaded successfully")
    logger.info(f"Service ready on {settings.HOST}:{settings.PORT}")

    yield

    # Shutdown
    logger.info("Shutting down gesture recognition service...")


# Create FastAPI app
app = FastAPI(
    title="Gesture Recognition API",
    description="Real-time gesture recognition service using MediaPipe",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include HTTP routes
app.include_router(api_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Gesture Recognition API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "websocket": "ws://localhost:8000/api/v1/gesture/stream",
            "http_api": "/api/v1",
            "docs": "/docs"
        }
    }


@app.websocket("/api/v1/gesture/stream")
async def gesture_stream(websocket: WebSocket):
    """
    WebSocket endpoint for real-time gesture recognition from video stream.

    Client should send messages in the following format:
    {
        "frame": "<base64_encoded_image>",
        "frame_id": 123,
        "timestamp": 1234567890
    }

    Server responds with:
    {
        "frame_id": 123,
        "timestamp": 1234567890,
        "inference_time_ms": 45.5,
        "gestures": [...],
        "hand_landmarks": [...]
    }
    """
    await websocket.accept()
    client_host = websocket.client.host if websocket.client else "unknown"
    logger.info(f"WebSocket connection established from {client_host}")

    # 处理状态跟踪
    last_processed_frame_id = 0
    processing = False

    try:
        while True:
            # 非阻塞接收消息，跳过堆积的旧帧
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.001)
            except asyncio.TimeoutError:
                # 没有新消息，继续下一轮
                await asyncio.sleep(0.001)
                continue

            request = json.loads(data)

            # 如果正在处理上一帧，跳过这一帧（除非是更新的帧）
            current_frame_id = request.get('frame_id', 0)
            if processing and current_frame_id <= last_processed_frame_id + 2:
                # 跳过旧帧
                continue

            # 验证请求
            if not validate_frame_request(request):
                await websocket.send_json({
                    "error": "Invalid request format",
                    "message": "Request must contain 'frame' field with base64 encoded image"
                })
                continue

            processing = True

            try:
                # 解码 base64 图像
                frame_bytes = base64.b64decode(request['frame'])

                # 识别手势（在线程池中运行避免阻塞）
                loop = asyncio.get_event_loop()
                gestures, hand_landmarks, inference_time = await loop.run_in_executor(
                    None,
                    gesture_service.recognize_from_bytes,
                    frame_bytes,
                    True  # return_landmarks
                )

                # 构建并发送响应
                response = build_response(gestures, hand_landmarks, inference_time, request)
                await websocket.send_json(response)

                last_processed_frame_id = current_frame_id

            except ValueError as e:
                logger.error(f"Image processing error: {e}")
                await websocket.send_json({
                    "frame_id": request.get('frame_id'),
                    "error": "Failed to process image",
                    "message": str(e)
                })
            except Exception as e:
                logger.error(f"Recognition error: {e}")
                await websocket.send_json({
                    "frame_id": request.get('frame_id'),
                    "error": "Recognition failed",
                    "message": str(e)
                })
            finally:
                processing = False

    except WebSocketDisconnect:
        logger.info(f"WebSocket connection closed by {client_host}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        logger.info(f"WebSocket connection ended for {client_host}")
