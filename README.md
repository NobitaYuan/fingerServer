# 手势识别后端服务

基于 MediaPipe Tasks API 和 FastAPI + WebSocket 的实时手势识别后端服务。

## 功能特性

- **实时视频流处理**：基于 WebSocket 的实时视频流手势识别
- **支持 7 种手势**：👍 点赞、👎 踩、✌️ 胜利、☝️ 指向上、✊ 握拳、👋 张开手掌、🤟 爱你
- **手部关键点检测**：返回每个检测到的 21 个手部关键点
- **线程安全**：使用线程局部存储高效处理并发请求
- **自动生成 API 文档**：交互式 Swagger UI 文档

## 项目结构

```
fingerServer/
├── app/
│   ├── main.py                     # FastAPI 应用入口 + WebSocket 路由
│   ├── config.py                   # 配置管理
│   ├── api/
│   │   ├── routes.py               # HTTP API 端点
│   │   └── schemas.py              # Pydantic 数据模型
│   ├── services/
│   │   ├── gesture_service.py      # 手势识别业务逻辑
│   │   └── video_processor.py      # 视频流处理
│   ├── models/
│   │   └── model_manager.py        # 线程安全的模型管理
│   └── utils/
│       ├── image_utils.py          # 图像处理工具
│       └── logger.py               # 日志配置
├── models/
│   └── gesture_recognizer.task     # MediaPipe 模型文件
├── requirements.txt
├── .env
└── README.md
```

## 安装

### 环境要求

- Python 3.8 或更高版本
- pip

### 安装步骤

1. **进入项目目录**：
   ```bash
   cd d:/coding/fingerServer
   ```

2. **安装依赖**：
   ```bash
   pip install -r requirements.txt
   ```

3. **下载 MediaPipe 模型**：

   从 Google Cloud Storage 下载手势识别模型：
   ```bash
   # 使用 wget
   wget https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task -P models/

   # 或使用 curl
   curl -L https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task -o models/gesture_recognizer.task
   ```

   也可以通过运行原始 notebook 来下载模型：
   ```bash
   # 启动 Jupyter 并运行 notebook 单元格下载模型
   jupyter notebook gesture_recognizer.ipynb
   ```

4. **配置环境变量**（可选）：
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，设置你的偏好配置
   ```

## 运行服务

### 开发模式

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 生产模式

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

服务将启动在 `http://localhost:8000`

## API 文档

服务启动后，访问：

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## API 接口说明

### WebSocket 接口（主要接口）

#### `ws://localhost:8000/api/v1/gesture/stream`

从视频流实时识别手势。

**客户端请求格式**：
```json
{
  "frame": "<base64编码的图片>",
  "frame_id": 123,
  "timestamp": 1234567890
}
```

**服务端响应格式**：
```json
{
  "frame_id": 123,
  "timestamp": 1234567890,
  "inference_time_ms": 45.5,
  "gestures": [
    {
      "category_name": "Thumbs_Up",
      "score": 0.95,
      "category_index": 0,
      "handedness": "Left"
    }
  ],
  "hand_landmarks": [
    {"x": 0.5, "y": 0.3, "z": 0.0},
    {"x": 0.52, "y": 0.32, "z": -0.01},
    ...
  ]
}
```

### HTTP 接口

#### `POST /api/v1/gesture/recognize`

识别单张图片中的手势。

**请求参数**：
- `file` (UploadFile, 可选): 上传的图片文件
- `image_base64` (string, 可选): Base64 编码的图片字符串
- `return_landmarks` (boolean, 可选): 是否返回手部关键点（默认：true）

**响应**：
```json
{
  "success": true,
  "data": {
    "inference_time_ms": 45.5,
    "gestures": [
      {
        "category_name": "Thumbs_Up",
        "score": 0.95,
        "category_index": 0,
        "handedness": "Left"
      }
    ],
    "hand_landmarks": [...]
  }
}
```

#### `GET /api/v1/health`

健康检查接口。

**响应**：
```json
{
  "status": "healthy",
  "model_loaded": true,
  "version": "1.0.0"
}
```

#### `GET /api/v1/gestures`

获取支持的手势列表。

**响应**：
```json
{
  "gestures": [
    {"name": "Thumbs_Up", "emoji": "👍"},
    {"name": "Thumbs_Down", "emoji": "👎"},
    {"name": "Victory", "emoji": "✌️"},
    {"name": "Pointing_Up", "emoji": "☝️"},
    {"name": "Closed_Fist", "emoji": "✊"},
    {"name": "Open_Palm", "emoji": "👋"},
    {"name": "ILoveYou", "emoji": "🤟"}
  ]
}
```

## 客户端示例

### Python WebSocket 客户端

```python
import asyncio
import websockets
import json
import base64
import time

async def test_websocket():
    uri = "ws://localhost:8000/api/v1/gesture/stream"

    async with websockets.connect(uri) as websocket:
        # 读取测试图片
        with open("test_image.jpg", "rb") as f:
            frame_bytes = f.read()
        frame_base64 = base64.b64encode(frame_bytes).decode('utf-8')

        # 发送帧
        request = {
            "frame": frame_base64,
            "frame_id": 1,
            "timestamp": int(time.time())
        }
        await websocket.send(json.dumps(request))

        # 接收响应
        response = await websocket.recv()
        result = json.loads(response)
        print(f"手势: {result['gestures'][0]['category_name']}")
        print(f"置信度: {result['gestures'][0]['score']}")
        print(f"推理时间: {result['inference_time_ms']}ms")

# 运行客户端
asyncio.run(test_websocket())
```

### Python HTTP 客户端

```python
import requests
import base64

# 读取并编码图片
with open("test_image.jpg", "rb") as f:
    image_bytes = f.read()
image_base64 = base64.b64encode(image_bytes).decode('utf-8')

# 发送请求
response = requests.post(
    "http://localhost:8000/api/v1/gesture/recognize",
    data={"image_base64": image_base64, "return_landmarks": True}
)

result = response.json()
print(f"手势: {result['data']['gestures'][0]['category_name']}")
print(f"置信度: {result['data']['gestures'][0]['score']}")
```

### JavaScript WebSocket 客户端（浏览器）

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/gesture/stream');

ws.onopen = () => {
    console.log('已连接到手势识别服务');

    // 发送视频帧
    const canvas = document.getElementById('canvas');
    const frameData = canvas.toDataURL('image/jpeg', 0.8);

    ws.send(JSON.stringify({
        frame: frameData.split(',')[1],  // 移除 data URL 前缀
        frame_id: 1,
        timestamp: Date.now()
    }));
};

ws.onmessage = (event) => {
    const result = JSON.parse(event.data);
    if (result.gestures && result.gestures.length > 0) {
        console.log(`手势: ${result.gestures[0].category_name}`);
        console.log(`置信度: ${result.gestures[0].score}`);
        console.log(`推理时间: ${result.inference_time_ms}ms`);
    }
};

ws.onerror = (error) => {
    console.error('WebSocket 错误:', error);
};

ws.onclose = () => {
    console.log('已断开手势识别服务连接');
};
```

## 性能优化

服务实现了多种优化策略：

1. **线程局部存储**：每个工作线程维护自己的模型实例，避免线程安全问题
2. **异步处理**：CPU 密集型识别任务在线程池中运行，不阻塞事件循环
3. **高效的图像处理**：直接的字节到图像转换，避免不必要的复制
4. **可配置的跳帧**：可以跳过部分帧以减少处理负载

### 环境变量配置

通过 `.env` 文件调整性能：

```env
# 最大并发 WebSocket 连接数
MAX_CONCURRENT_STREAMS=10

# 跳帧设置（0=处理所有帧，1=跳过1帧处理1帧）
FRAME_SKIP=0

# WebSocket 最大消息大小（字节）
WS_MAX_SIZE=10485760
```

## 支持的手势

| 手势 | 表情 | 描述 |
|---------|-------|-------------|
| Thumbs_Up | 👍 | 点赞 |
| Thumbs_Down | 👎 | 踩 |
| Victory | ✌️ | 胜利手势 |
| Pointing_Up | ☝️ | 指向上 |
| Closed_Fist | ✊ | 握拳 |
| Open_Palm | 👋 | 张开手掌 |
| ILoveYou | 🤟 | 爱你手势 |

## 故障排查

### 模型文件未找到

如果遇到模型未找到的错误：
```bash
# 确认模型文件存在
ls -la models/gesture_recognizer.task

# 如果缺失则下载
wget https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task -P models/
```

### 导入错误

如果遇到导入错误：
```bash
# 重新安装依赖
pip install -r requirements.txt --force-reinstall
```

### 连接被拒绝

如果 WebSocket 连接被拒绝：
- 检查服务是否运行：访问 `http://localhost:8000/docs` 应该可以打开
- 确认没有防火墙阻止连接
- 检查服务日志是否有错误

## 快速测试

1. **启动服务**：
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **使用测试客户端**（需要一张测试图片）：
   ```bash
   python test_websocket.py test_image.jpg
   ```

3. **访问 API 文档**：
   打开浏览器访问 http://localhost:8000/docs

## 许可证

本项目使用 MediaPipe，遵循 Apache License 2.0 许可证。

更多详情请查看 [MediaPipe 文档](https://developers.google.com/mediapipe)。
