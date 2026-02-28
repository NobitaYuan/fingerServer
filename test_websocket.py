"""Simple WebSocket client for testing the gesture recognition service."""

import asyncio
import websockets
import json
import base64
import sys
from pathlib import Path


async def test_websocket(image_path: str):
    """Test the WebSocket endpoint with a single image."""
    uri = "ws://localhost:8000/api/v1/gesture/stream"

    # Read and encode image
    print(f"Reading image from: {image_path}")
    try:
        with open(image_path, "rb") as f:
            frame_bytes = f.read()
        frame_base64 = base64.b64encode(frame_bytes).decode('utf-8')
        print(f"Image size: {len(frame_bytes)} bytes")
    except FileNotFoundError:
        print(f"Error: Image file not found: {image_path}")
        return

    # Connect to WebSocket
    print(f"Connecting to {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected!")

            # Send frame
            request = {
                "frame": frame_base64,
                "frame_id": 1,
                "timestamp": int(asyncio.get_event_loop().time())
            }

            print("Sending frame...")
            await websocket.send(json.dumps(request))

            # Receive response
            print("Waiting for response...")
            response = await websocket.recv()
            result = json.loads(response)

            # Display results
            print("\n" + "="*50)
            print("RECOGNITION RESULT")
            print("="*50)

            if "error" in result:
                print(f"Error: {result['error']}")
                if "message" in result:
                    print(f"Message: {result['message']}")
            else:
                print(f"Frame ID: {result.get('frame_id')}")
                print(f"Inference Time: {result.get('inference_time_ms')}ms")

                gestures = result.get('gestures', [])
                if gestures:
                    print(f"\nGesture Detected:")
                    for gesture in gestures:
                        print(f"  - {gesture['category_name']}: {gesture['score']:.2%} confidence")
                        if gesture.get('handedness'):
                            print(f"    Hand: {gesture['handedness']}")
                else:
                    print("\nNo gesture detected")

                landmarks = result.get('hand_landmarks', [])
                if landmarks:
                    print(f"\nHand Landmarks: {len(landmarks)} points detected")
                    print(f"  First point: x={landmarks[0]['x']:.3f}, y={landmarks[0]['y']:.3f}, z={landmarks[0]['z']:.3f}")

            print("="*50 + "\n")

    except ConnectionRefusedError:
        print("Error: Connection refused. Make sure the server is running on ws://localhost:8000")
    except Exception as e:
        print(f"Error: {e}")


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print("Usage: python test_websocket.py <image_path>")
        print("\nExample:")
        print("  python test_websocket.py test_image.jpg")
        print("\nNote: Make sure the server is running first:")
        print("  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000")
        sys.exit(1)

    image_path = sys.argv[1]
    asyncio.run(test_websocket(image_path))


if __name__ == "__main__":
    main()
