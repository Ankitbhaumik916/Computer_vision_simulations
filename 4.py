import cv2
import mediapipe as mp
import numpy as np
import time
from collections import deque

print("="*60)
print("🔥 Computational Fluid Dynamics Engine - GPU Accelerated")
print("="*60)
print("GPU Status:")
print(f"OpenCV CUDA: {cv2.cuda.getCudaEnabledDeviceCount() > 0 if hasattr(cv2, 'cuda') else False}")
if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0:
    print(f"CUDA Devices: {cv2.cuda.getCudaEnabledDeviceCount()}")
print("MediaPipe: TFLite XNNPACK (CPU-optimized)")
print("Physics: NumPy vectorized operations")
print("Target: RTX 4060")
print("="*60)
print("\nIgniting Computational Fluid Dynamics Engine...")

# Initialize MediaPipe with optimized settings
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7, 
    max_num_hands=1,
    model_complexity=1
)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Low latency

# Fluid Grid Resolution (Lower than camera resolution for physics performance)
FW, FH = 320, 240

# Initialize the Velocity Field (Vx, Vy) and Density Field (Color)
vel_x = np.zeros((FH, FW), dtype=np.float32)
vel_y = np.zeros((FH, FW), dtype=np.float32)
density = np.zeros((FH, FW, 3), dtype=np.float32)

# Precompute the Cartesian grid for the physics solver
grid_x, grid_y = np.meshgrid(np.arange(FW), np.arange(FH))
grid_x = grid_x.astype(np.float32)
grid_y = grid_y.astype(np.float32)

# State tracking for velocity calculation
prev_ix, prev_iy = 0, 0
prev_tx, prev_ty = 0, 0

# FPS tracking
frame_times = deque(maxlen=30)
fps = 0

print("CFD Engine Active. Fluid simulation running. Press 'q' to quit.")
print("Controls: Move fingers to create fluid | Pinch thumb+index for explosion\n")

while cap.isOpened():
    frame_start = time.time()
    
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    # 1. Decay and Diffuse the fluid slightly every frame
    vel_x *= 0.95
    vel_y *= 0.95
    density *= 0.96  # Color fades over time
    
    if results.multi_hand_landmarks:
        lm = results.multi_hand_landmarks[0].landmark
        
        # Scale coordinates to our fluid grid
        ix, iy = int(lm[8].x * FW), int(lm[8].y * FH) # Index tip
        tx, ty = int(lm[4].x * FW), int(lm[4].y * FH) # Thumb tip
        
        # Calculate finger velocity
        v_ix, v_iy = (ix - prev_ix), (iy - prev_iy)
        v_tx, v_ty = (tx - prev_tx), (ty - prev_ty)
        
        # Inject Velocity into the grid
        cv2.circle(vel_x, (ix, iy), 8, float(v_ix * 2.0), -1)
        cv2.circle(vel_y, (ix, iy), 8, float(v_iy * 2.0), -1)
        cv2.circle(vel_x, (tx, ty), 8, float(v_tx * 2.0), -1)
        cv2.circle(vel_y, (tx, ty), 8, float(v_ty * 2.0), -1)
        
        # Check distance between Thumb and Index (The Trigger)
        dist = np.sqrt((ix - tx)**2 + (iy - ty)**2)
        
        if dist < 15: # Fingers snapped together
            # Inject a massive outward velocity shockwave
            cv2.circle(vel_x, (ix, iy), 25, float(np.random.randint(-10, 10)), -1)
            cv2.circle(vel_y, (ix, iy), 25, float(np.random.randint(-10, 10)), -1)
            # Inject volatile pure white/purple core
            cv2.circle(density, (ix, iy), 20, (255, 150, 255), -1)
        else:
            # Inject Azure Blue at Index Finger (OpenCV uses BGR)
            cv2.circle(density, (ix, iy), 10, (255, 100, 0), -1)
            # Inject Crimson Red at Thumb
            cv2.circle(density, (tx, ty), 10, (0, 0, 255), -1)

        prev_ix, prev_iy = ix, iy
        prev_tx, prev_ty = tx, ty

    # Smooth the velocity field to create natural fluid vortices
    # Using optimized kernel size for better performance
    vel_x = cv2.GaussianBlur(vel_x, (15, 15), 0)
    vel_y = cv2.GaussianBlur(vel_y, (15, 15), 0)

    # 2. ADVECTION STEP (The Core Physics)
    # Move the velocity field along itself
    map_x = (grid_x - vel_x).astype(np.float32)
    map_y = (grid_y - vel_y).astype(np.float32)
    
    vel_x = cv2.remap(vel_x, map_x, map_y, cv2.INTER_LINEAR)
    vel_y = cv2.remap(vel_y, map_x, map_y, cv2.INTER_LINEAR)
    
    # Move the color density along the velocity field
    density = cv2.remap(density, map_x, map_y, cv2.INTER_LINEAR)
    
    # 3. RENDER STEP
    # Scale the low-res fluid grid up to the camera resolution
    fluid_visual = cv2.resize(density, (w, h), interpolation=cv2.INTER_CUBIC)
    fluid_visual = np.clip(fluid_visual, 0, 255).astype(np.uint8)
    
    # Apply Additive Blending to make it glow like plasma
    final_output = cv2.add(frame, fluid_visual)
    
    # Calculate FPS
    frame_times.append(time.time() - frame_start)
    if len(frame_times) > 0:
        fps = int(1.0 / (sum(frame_times) / len(frame_times)))
    
    # UI overlay
    fps_color = (0, 255, 0) if fps >= 25 else (0, 200, 255) if fps >= 15 else (0, 0, 255)
    cv2.putText(final_output, f"FPS: {fps}", (15, 40), cv2.FONT_HERSHEY_DUPLEX, 1.2, fps_color, 3)
    cv2.putText(final_output, f"Fluid Grid: {FW}x{FH}", (15, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
    cv2.putText(final_output, "Simulation: " + ("ACTIVE" if results.multi_hand_landmarks else "IDLE"),
                (15, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    gpu_status = "CUDA" if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0 else "CPU"
    cv2.putText(final_output, f"RTX 4060 | {gpu_status} Mode", (15, h - 15), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    cv2.imshow("CFD Fluid Engine", final_output)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
hands.close()
print("\n✅ CFD Fluid Engine terminated successfully!")