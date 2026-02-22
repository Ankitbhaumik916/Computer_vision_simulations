import asyncio
import json

import cv2
import mediapipe as mp
import websockets

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1,
)

cap = cv2.VideoCapture(0)


async def stream_hand_data(websocket):
    print("Client connected to ML Server.")
    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)

            payload = {"detected": False, "landmarks": []}

            if results.multi_hand_landmarks:
                payload["detected"] = True
                for lm in results.multi_hand_landmarks[0].landmark:
                    payload["landmarks"].append({"x": lm.x, "y": lm.y, "z": lm.z})

            await websocket.send(json.dumps(payload))
            await asyncio.sleep(0.01)
    except websockets.exceptions.ConnectionClosed:
        print("Client disconnected.")


async def main():
    print("Igniting ML WebSocket Server on ws://localhost:8765...")
    async with websockets.serve(stream_hand_data, "localhost", 8765):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
