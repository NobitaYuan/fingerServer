"""FastAPI application for gesture recognition."""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, Set
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.utils.logger import logger
from app.api.routes import router as api_router
from app.services.gesture_service import GestureService
from app.services.video_processor import build_response, validate_frame_request
from app.api.schemas import SUPPORTED_GESTURES


# Global gesture service instance
gesture_service: GestureService = None

# 专用线程池用于CPU密集型任务（手势识别）
# 根据 CPU 核心数配置，设置为 CPU 核心数的 2 倍以充分利用超线程
CPU_COUNT = os.cpu_count() or 4
WORKER_COUNT = CPU_COUNT * 2  # 翻倍线程数，提高并发处理能力
executor = ThreadPoolExecutor(
    max_workers=WORKER_COUNT,
    thread_name_prefix="gesture_worker"
)
logger.info(f"Initialized thread pool with {WORKER_COUNT} workers (CPU cores: {CPU_COUNT})")

# 活跃连接集合
active_connections: Set[WebSocket] = set()
MAX_CONNECTIONS = 5  # 最大并发WebSocket连接数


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
    executor.shutdown(wait=True)
    logger.info("Thread pool shutdown complete")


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
    # 检查连接数限制
    if len(active_connections) >= MAX_CONNECTIONS:
        await websocket.close(code=1008, reason=f"Server at maximum capacity ({MAX_CONNECTIONS} connections)")
        logger.warning(f"Rejected connection from {websocket.client.host if websocket.client else 'unknown'}: too many connections")
        return

    await websocket.accept()
    active_connections.add(websocket)
    client_host = websocket.client.host if websocket.client else "unknown"
    logger.info(f"WebSocket connection established from {client_host} (active: {len(active_connections)}/{MAX_CONNECTIONS})")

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
                # 识别手势（在专用线程池中运行，包括 base64 解码）
                loop = asyncio.get_event_loop()
                gestures, hand_landmarks, inference_time = await loop.run_in_executor(
                    executor,  # 使用专用线程池
                    gesture_service.recognize_from_base64,
                    request['frame'],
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
        active_connections.discard(websocket)
        logger.info(f"WebSocket connection ended for {client_host} (active: {len(active_connections)})")
