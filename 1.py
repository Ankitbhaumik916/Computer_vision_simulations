import cv2
import mediapipe as mp
import numpy as np
import time
import math
from collections import deque

# Check for CUDA/GPU support
print("=" * 50)
print("GPU/CUDA Acceleration Status:")
print(f"OpenCV CUDA enabled: {cv2.cuda.getCudaEnabledDeviceCount() > 0 if hasattr(cv2, 'cuda') else False}")
if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0:
    print(f"CUDA Devices: {cv2.cuda.getCudaEnabledDeviceCount()}")
    print(f"Current Device: {cv2.cuda.getDevice()}")
print("MediaPipe: Uses TFLite with CPU optimization (XNNPACK)")
print("=" * 50)

print("\nInitializing MediaPipe Hands...")
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7,
    max_num_hands=2,
    model_complexity=1 
)

print("Opening camera with optimized settings...")
# Try cv2.CAP_DSHOW for Windows DirectShow backend (faster)
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) 
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 60)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for lower latency

trail_points = deque(maxlen=25)

# FPS calculation variables
fps_counter = 0
fps_start_time = time.time()
current_fps = 0
frame_times = deque(maxlen=30)  # For smoother FPS calculation

# Helper function to generate rotating geometric shapes
def get_rotated_polygon(center, radius, sides, angle_offset):
    points = []
    for i in range(sides):
        angle = math.radians(angle_offset + i * (360 / sides))
        x = int(center[0] + radius * math.cos(angle))
        y = int(center[1] + radius * math.sin(angle))
        points.append([x, y])
    return np.array(points, np.int32)

print("Camera active. Press 'q' to quit.")
print("Effects: 4-5 fingers = MAGIC SHIELD | 1-2 fingers = NEON TRAIL\n")

while cap.isOpened():
    frame_start = time.time()
    
    ret, frame = cap.read()
    if not ret: 
        break
    
    frame = cv2.flip(frame, 1)
    h, w, c = frame.shape
    
    # Calculate FPS using rolling average for smoother display
    frame_times.append(time.time() - frame_start)
    if len(frame_times) > 0:
        current_fps = 1.0 / (sum(frame_times) / len(frame_times))
    
    # Use cv2.COLOR_BGR2RGB with optimized flags
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # MediaPipe processing (uses TFLite optimized for CPU)
    results = hands.process(rgb_frame)
    
    # Blank canvas for the VFX
    overlay = np.zeros_like(frame)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            
            # 1. Count how many fingers are up
            fingers_up = 0
            tips = [mp_hands.HandLandmark.INDEX_FINGER_TIP, mp_hands.HandLandmark.MIDDLE_FINGER_TIP, 
                    mp_hands.HandLandmark.RING_FINGER_TIP, mp_hands.HandLandmark.PINKY_TIP]
            pips = [mp_hands.HandLandmark.INDEX_FINGER_PIP, mp_hands.HandLandmark.MIDDLE_FINGER_PIP, 
                    mp_hands.HandLandmark.RING_FINGER_PIP, mp_hands.HandLandmark.PINKY_PIP]
            
            # Check 4 main fingers (if tip is higher than the PIP joint)
            for tip, pip in zip(tips, pips):
                if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y:
                    fingers_up += 1
            
            # Check Thumb (simplified logic comparing x coordinates)
            thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            thumb_ip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_IP]
            # Assumes right hand for mirror logic; adjust if needed
            if thumb_tip.x < thumb_ip.x: 
                fingers_up += 1

            # 2. Extract key points for positioning
            index_finger = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
            middle_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
            
            ix, iy = int(index_finger.x * w), int(index_finger.y * h)
            wx, wy = int(wrist.x * w), int(wrist.y * h)
            mx, my = int(middle_mcp.x * w), int(middle_mcp.y * h)
            
            # Center of the hand (roughly at the middle knuckle)
            hand_center = (mx, my)

            # --- DOCTOR STRANGE SHIELD EFFECT ---
            if fingers_up >= 4:  # If 4 or 5 fingers are open, trigger the shield
                trail_points.clear() # Clear the neon trail
                
                # Dynamic radius based on how close the hand is to the camera
                shield_radius = int(math.hypot(wx - mx, wy - my) * 1.5)
                
                # Dynamic rotation based on time
                t = time.time()
                angle_fast = t * 150
                angle_slow = t * -50
                
                # BGR Color for Magic (Golden Orange)
                magic_color = (0, 165, 255) 
                
                # Draw outer boundaries
                cv2.circle(overlay, hand_center, shield_radius, magic_color, 3)
                cv2.circle(overlay, hand_center, int(shield_radius * 0.9), magic_color, 1)
                cv2.circle(overlay, hand_center, int(shield_radius * 0.2), magic_color, -1) # Glowing core
                
                # Draw rotating squares (creates a star pattern)
                square1 = get_rotated_polygon(hand_center, shield_radius * 0.9, 4, angle_fast)
                square2 = get_rotated_polygon(hand_center, shield_radius * 0.9, 4, angle_fast + 45)
                cv2.polylines(overlay, [square1], True, magic_color, 2)
                cv2.polylines(overlay, [square2], True, magic_color, 2)
                
                # Draw a slowly rotating inner octagon
                octagon = get_rotated_polygon(hand_center, shield_radius * 0.6, 8, angle_slow)
                cv2.polylines(overlay, [octagon], True, magic_color, 3)
                
            # --- NEON TRAIL EFFECT ---
            elif fingers_up <= 2: # Only 1 or 2 fingers up, do the trail
                trail_points.appendleft((ix, iy))
                for i in range(1, len(trail_points)):
                    thickness = int(np.interp(i, [0, 25], [20, 1]))
                    cv2.line(overlay, trail_points[i-1], trail_points[i], (255, 0, 255), thickness)
                cv2.circle(overlay, (ix, iy), 15, (255, 255, 0), cv2.FILLED)
            
            else:
                trail_points.clear() # Clear if transitioning

    else:
        if len(trail_points) > 0:
            trail_points.pop()

    # Blend the overlay. Using cv2.add makes colors "pop" and glow more intensely
    final_output = cv2.add(frame, overlay)
    
    # UI Elements - Performance optimized text rendering
    effect_text = "MAGIC SHIELD" if 'fingers_up' in locals() and fingers_up >= 4 else "NEON TRAIL" if 'fingers_up' in locals() and fingers_up <= 2 else "IDLE"
    
    # FPS with color coding (green=good, yellow=ok, red=low)
    fps_color = (0, 255, 0) if current_fps >= 25 else (0, 255, 255) if current_fps >= 15 else (0, 0, 255)
    cv2.putText(final_output, f"FPS: {current_fps:.1f}", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 1.2, fps_color, 3)
    cv2.putText(final_output, f"Effect: {effect_text}", (10, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    cv2.putText(final_output, f"RTX 4060 Ready | GPU: {'CUDA' if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0 else 'CPU'}", 
                (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    cv2.imshow("Hand Tracking VFX", final_output)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
hands.close()
print("\nApplication closed successfully!")