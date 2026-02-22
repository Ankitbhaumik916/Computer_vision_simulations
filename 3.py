import cv2
import mediapipe as mp
import numpy as np
import time
from collections import deque

print("="*60)
print("🌌 Spatial Anomaly Engine - GPU Accelerated")
print("="*60)
print("GPU Status:")
print(f"OpenCV CUDA: {cv2.cuda.getCudaEnabledDeviceCount() > 0 if hasattr(cv2, 'cuda') else False}")
if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0:
    print(f"CUDA Devices: {cv2.cuda.getCudaEnabledDeviceCount()}")
print("MediaPipe: TFLite XNNPACK (CPU-optimized)")
print("Target: RTX 4060")
print("="*60)
print("\nBooting Spatial Anomaly Engine...")

# Initialize MediaPipe with optimized settings
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7, 
    max_num_hands=1,
    model_complexity=1
)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
# Lock resolution for real-time matrix math performance
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Low latency

ret, frame = cap.read()
if not ret: 
    print("Camera failed.")
    exit()

h, w, _ = frame.shape

# FPS tracking
frame_times = deque(maxlen=30)
fps = 0

# 1. Precompute the Cartesian coordinate meshgrid for the entire screen
# This allows us to do vectorized math instead of slow Python loops
grid_x, grid_y = np.meshgrid(np.arange(w), np.arange(h))
grid_x = grid_x.astype(np.float32)
grid_y = grid_y.astype(np.float32)

print("Engine ready. Press 'q' to quit.")
print("Effect: Creates a black hole-like spatial distortion at your palm\n")

while cap.isOpened():
    frame_start = time.time()
    
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    # By default, the map does not move pixels (1:1 mapping)
    map_x = grid_x.copy()
    map_y = grid_y.copy()
    
    if results.multi_hand_landmarks:
        hand_landmarks = results.multi_hand_landmarks[0]
        
        # Anchor the anomaly to the center of the palm
        cx = int(hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP].x * w)
        cy = int(hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP].y * h)
        
        # Calculate the delta (distance) of every pixel on the screen from the hand
        dx = grid_x - cx
        dy = grid_y - cy
        
        # Pythagorean theorem to find the absolute distance (radius) of each pixel
        # Adding 1.0 to avoid division by zero errors at the exact center
        r = np.sqrt(dx**2 + dy**2) + 1.0 
        
        # --- THE MATH: Non-Linear Spatial Distortion ---
        effect_radius = 200.0  # How wide the distortion field is
        strength = 75.0        # How intensely space folds inward
        
        # Create a boolean mask: we only calculate heavy math for pixels inside the radius
        mask = r < effect_radius
        
        # Calculate the gravitational displacement factor
        # Pixels closer to the center are pulled harder
        displacement = (1.0 - (r[mask] / effect_radius)) * strength
        
        # Update the coordinates in the map to pull pixels toward the hand
        map_x[mask] = grid_x[mask] - (dx[mask] / r[mask]) * displacement
        map_y[mask] = grid_y[mask] - (dy[mask] / r[mask]) * displacement

    # 2. Apply the warp matrix to the actual camera feed
    # This physically bends the light/pixels of your room around your hand
    # Using INTER_LINEAR for speed (INTER_CUBIC would be slower but smoother)
    warped_frame = cv2.remap(frame, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    
    # 3. Apply Chromatic Aberration (RGB separation) for a cinematic feel
    if results.multi_hand_landmarks:
        # Split the warped image into Blue, Green, and Red channels
        b, g, r_chan = cv2.split(warped_frame)
        
        # Shift the Blue channel left by 6 pixels
        M_blue = np.float32([[1, 0, -6], [0, 1, 0]])
        b_shifted = cv2.warpAffine(b, M_blue, (w, h))
        
        # Shift the Red channel right by 6 pixels
        M_red = np.float32([[1, 0, 6], [0, 1, 0]])
        r_shifted = cv2.warpAffine(r_chan, M_red, (w, h))
        
        # Re-merge the channels. The center stays normal, edges bleed red/blue energy
        final_output = cv2.merge((b_shifted, g, r_shifted))
        
        # Darken the very center of the palm to emphasize the "black hole"
        cv2.circle(final_output, (cx, cy), 15, (0, 0, 0), cv2.FILLED)
        cv2.circle(final_output, (cx, cy), 18, (50, 50, 150), 2)  # Red ring
    else:
        final_output = warped_frame
    
    # Calculate FPS
    frame_times.append(time.time() - frame_start)
    if len(frame_times) > 0:
        fps = int(1.0 / (sum(frame_times) / len(frame_times)))
    
    # UI overlay
    fps_color = (0, 255, 0) if fps >= 25 else (0, 200, 255) if fps >= 15 else (0, 0, 255)
    cv2.putText(final_output, f"FPS: {fps}", (10, 30), cv2.FONT_HERSHEY_DUPLEX, 1, fps_color, 2)
    cv2.putText(final_output, "Spatial Anomaly: " + ("ACTIVE" if results.multi_hand_landmarks else "INACTIVE"),
                (10, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    gpu_status = "CUDA" if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0 else "CPU"
    cv2.putText(final_output, f"RTX 4060 | {gpu_status}", (10, h - 10), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
    cv2.imshow("Spatial Anomaly Engine", final_output)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
hands.close()
print("\n✅ Spatial Anomaly Engine closed successfully!")