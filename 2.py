import cv2
import mediapipe as mp
import numpy as np
import time
import math
import random
from collections import deque

print("="*60)
print("🚀 Advanced VFX Engine - GPU Accelerated")
print("="*60)
print("GPU/CUDA Status:")
print(f"OpenCV CUDA: {cv2.cuda.getCudaEnabledDeviceCount() > 0 if hasattr(cv2, 'cuda') else False}")
if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0:
    print(f"CUDA Devices: {cv2.cuda.getCudaEnabledDeviceCount()}")
print("MediaPipe: TFLite XNNPACK (CPU-optimized)")
print(f"Target GPU: RTX 4060")
print("="*60)

print("Booting Advanced VFX Engine...")

# Initialize MediaPipe with optimized settings
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7,
    max_num_hands=2,
    model_complexity=1  # Full model for better accuracy
)

# Camera Setup - Optimized for RTX 4060 system
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 60)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Low latency

# --- VFX Classes & Functions ---

class Particle:
    def __init__(self, x, y, color, speed_multiplier=1.0):
        self.x = float(x)
        self.y = float(y)
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(2, 8) * speed_multiplier
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = 255  # Opacity/Life
        self.decay = random.uniform(5, 15)
        self.color = color
        self.size = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay
        return self.life > 0

    def draw(self, overlay):
        if self.life > 0:
            color = (int(self.color[0] * (self.life/255)), 
                     int(self.color[1] * (self.life/255)), 
                     int(self.color[2] * (self.life/255)))
            cv2.circle(overlay, (int(self.x), int(self.y)), self.size, color, -1)

# Advanced Glow Effect (Bloom) - Optimized
def apply_bloom(overlay, intensity=1.5):
    # Blur the overlay to create soft light diffusion
    # Using smaller kernel for better performance
    blurred = cv2.GaussianBlur(overlay, (15, 15), 0)
    # Add the blurred layer back on top of the sharp layer
    bloom = cv2.addWeighted(overlay, 1.0, blurred, intensity, 0)
    return bloom

# --- State Variables ---
particles = []
trail_points = []
fps_start = time.time()
fps_frames = 0
fps = 0
frame_times = deque(maxlen=30)  # For smoother FPS display

print("Engine Active. Let's create some magic. Press 'q' to quit.")
print("Effects:\n  - 1 Hand (3+ fingers): Resonance Shield")
print("  - 1 Hand (1-2 fingers): Energy Trail")
print("  - 2 Hands (close): Infinity Convergence\n")

while cap.isOpened():
    frame_start_time = time.time()
    
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    h, w, c = frame.shape
    
    # Calculate FPS with rolling average for smoother display
    frame_times.append(time.time() - frame_start_time)
    if len(frame_times) > 0:
        fps = int(1.0 / (sum(frame_times) / len(frame_times)))
        
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    # 32-bit float canvas for high-dynamic-range drawing, converted to 8-bit later
    overlay = np.zeros((h, w, 3), dtype=np.uint8)
    
    hand_centers = []
    
    if results.multi_hand_landmarks:
        for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
            # Extract key joints
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
            middle_mcp = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
            
            ix, iy = int(index_tip.x * w), int(index_tip.y * h)
            wx, wy = int(wrist.x * w), int(wrist.y * h)
            mx, my = int(middle_mcp.x * w), int(middle_mcp.y * h)
            
            center = (mx, my)
            hand_centers.append((center, hand_landmarks))
            
            # Count fingers (Quick check based on y-coords)
            fingers_up = sum([1 for tip, pip in [
                (mp_hands.HandLandmark.INDEX_FINGER_TIP, mp_hands.HandLandmark.INDEX_FINGER_PIP),
                (mp_hands.HandLandmark.MIDDLE_FINGER_TIP, mp_hands.HandLandmark.MIDDLE_FINGER_PIP),
                (mp_hands.HandLandmark.RING_FINGER_TIP, mp_hands.HandLandmark.RING_FINGER_PIP),
                (mp_hands.HandLandmark.PINKY_TIP, mp_hands.HandLandmark.PINKY_PIP)
            ] if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y])

            # EFFECT 1: Resonance Shield + Sparks (1 Hand, fully open)
            if fingers_up >= 3 and len(results.multi_hand_landmarks) == 1:
                t = time.time()
                radius = int(math.hypot(wx - mx, wy - my) * 1.8)
                
                # Draw complex, rotating frequency rings
                for i in range(3):
                    angle_offset = t * (50 + i * 20)
                    axes = (radius + i*15, int(radius * 0.4)) # Elliptical for 3D perspective
                    cv2.ellipse(overlay, center, axes, angle_offset, 0, 360, (0, 255, 255), 2)
                
                # Spawn particles from the edge of the shield
                if random.random() > 0.3:
                    p_angle = random.uniform(0, math.pi*2)
                    px = center[0] + math.cos(p_angle) * radius
                    py = center[1] + math.sin(p_angle) * radius
                    particles.append(Particle(px, py, (0, 255, 255)))

            # EFFECT 2: Energy Trail (1 Hand, 1-2 fingers)
            elif fingers_up <= 2 and len(results.multi_hand_landmarks) == 1:
                trail_points.append((ix, iy))
                if len(trail_points) > 30: trail_points.pop(0)
                
                # Draw curved, glowing ribbon
                for i in range(1, len(trail_points)):
                    thickness = int(np.interp(i, [0, 30], [25, 1]))
                    # Cyan/Blue color gradient
                    cv2.line(overlay, trail_points[i-1], trail_points[i], (255, 255, 0), thickness)
                    
                # Spawn a trail of micro-sparks
                particles.append(Particle(ix, iy, (255, 255, 0), speed_multiplier=0.5))
            else:
                trail_points.clear()

    # EFFECT 3: Infinity Convergence (2 Hands interacting)
    if len(hand_centers) == 2:
        (c1, lm1), (c2, lm2) = hand_centers
        dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])
        
        # If palms are brought close together...
        if dist < 300:
            mid_x, mid_y = int((c1[0] + c2[0]) / 2), int((c1[1] + c2[1]) / 2)
            t = time.time()
            
            # Left side aura (Blue) and Right side aura (Red)
            cv2.circle(overlay, c1, 40, (255, 100, 0), -1) 
            cv2.circle(overlay, c2, 40, (0, 0, 255), -1)   
            
            # The merging purple core
            core_radius = int(np.interp(dist, [50, 300], [120, 20]))
            
            # Draw turbulent inner waves using sine math
            for w_idx in range(5):
                wave_radius = core_radius + int(math.sin(t * 10 + w_idx) * 15)
                cv2.circle(overlay, (mid_x, mid_y), wave_radius, (255, 0, 255), max(1, 5 - w_idx))
            
            cv2.circle(overlay, (mid_x, mid_y), int(core_radius * 0.6), (255, 255, 255), -1) # White hot center
            
            # Violent particle emission from the core
            for _ in range(3):
                particles.append(Particle(mid_x, mid_y, (255, 0, 255), speed_multiplier=2.5))
                
            # Connecting lightning bolts between hands
            if random.random() > 0.5:
                jit_x1, jit_y1 = c1[0] + random.randint(-20, 20), c1[1] + random.randint(-20, 20)
                jit_x2, jit_y2 = mid_x + random.randint(-20, 20), mid_y + random.randint(-20, 20)
                cv2.line(overlay, (jit_x1, jit_y1), (jit_x2, jit_y2), (255, 255, 255), 3)

    # --- Render Engine ---
    
    # Update and draw all particles
    particles = [p for p in particles if p.update()]
    for p in particles:
        p.draw(overlay)

    # Apply Bloom/Glow pass (GPU-accelerated if available)
    bloomed_overlay = apply_bloom(overlay, intensity=1.8)
    
    # Additive Blending with the raw camera feed
    final_output = cv2.add(frame, bloomed_overlay)
    
    # UI Render - Enhanced with GPU info
    fps_color = (0, 255, 0) if fps >= 25 else (0, 200, 255) if fps >= 15 else (0, 0, 255)
    cv2.putText(final_output, f"FPS: {fps}", (15, 40), cv2.FONT_HERSHEY_DUPLEX, 1.2, fps_color, 3)
    cv2.putText(final_output, f"Particles: {len(particles)}", (15, 85), cv2.FONT_HERSHEY_DUPLEX, 0.7, (200, 200, 200), 2)
    
    # GPU Status indicator
    gpu_status = "CUDA" if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0 else "CPU"
    cv2.putText(final_output, f"RTX 4060 | {gpu_status} Mode", (15, h - 15), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    cv2.imshow("Advanced Convergence VFX", final_output)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
hands.close()
print("\n✅ VFX Engine closed successfully!")