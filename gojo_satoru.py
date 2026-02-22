import cv2
import mediapipe as mp
import numpy as np
import time
import math
from collections import deque

print("="*70)
print("🔵 JUJUTSU KAISEN - SATORU GOJO LIMITLESS 🔴")
print("="*70)
print(f"OpenCV CUDA: {cv2.cuda.getCudaEnabledDeviceCount() > 0 if hasattr(cv2, 'cuda') else False}")
print("MediaPipe: TFLite XNNPACK | Target: RTX 4060")
print("="*70)

# Initialize MediaPipe for 2 hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7, max_num_hands=2, model_complexity=1)

# Camera
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 60)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

class Particle:
    def __init__(self, x, y, color, speed=1.0):
        self.x, self.y = float(x), float(y)
        angle = np.random.uniform(0, math.pi * 2)
        spd = np.random.uniform(5, 20) * speed
        self.vx, self.vy = math.cos(angle) * spd, math.sin(angle) * spd
        self.life = 255
        self.color = color
        self.size = np.random.randint(3, 8)
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.97
        self.vy *= 0.97
        self.life -= np.random.uniform(3, 7)
        return self.life > 0
    
    def draw(self, img):
        if self.life > 0:
            alpha = self.life / 255
            c = tuple(int(v * alpha) for v in self.color)
            cv2.circle(img, (int(self.x), int(self.y)), self.size, c, -1)
            cv2.circle(img, (int(self.x), int(self.y)), self.size + 3, c, 1)

particles = []
frame_times = deque(maxlen=30)
fps = 0

print("\n✓ Limitless Activated")
print("🔴 RIGHT hand = RED (Repulsion)")
print("🔵 LEFT hand = BLUE (Attraction)")  
print("🟣 BOTH hands = HOLLOW PURPLE\n")

while cap.isOpened():
    t_start = time.time()
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    h, w = frame.shape[:2]
    
    results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    overlay = np.zeros_like(frame)
    
    red_pos = blue_pos = None
    
    if results.multi_hand_landmarks and results.multi_handedness:
        for hand_lm, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
            label = handedness.classification[0].label
            tip = hand_lm.landmark[8]
            x, y = int(tip.x * w), int(tip.y * h)
            
            if label == "Left":  # RIGHT hand = RED
                red_pos = (x, y)
                r = 120
                t = time.time()
                
                # Explosive rings
                for i in range(15):
                    offset = (t * 400 + i * 25) % 200
                    rad = int(r * 0.4 + offset)
                    alpha = 1 - offset/200
                    cv2.circle(overlay, red_pos, rad, (0, 0, int(255*alpha)), max(2, int(8*alpha)))
                
                # Core
                cv2.circle(overlay, red_pos, 40, (50, 50, 255), -1)
                cv2.circle(overlay, red_pos, 30, (150, 150, 255), -1)
                cv2.circle(overlay, red_pos, 20, (255, 255, 255), -1)
                
                # Spikes
                for i in range(20):
                    a = t * 6 + i * math.pi / 10
                    x1 = x + int(math.cos(a) * r * 0.6)
                    y1 = y + int(math.sin(a) * r * 0.6)
                    x2 = x + int(math.cos(a) * (r + 50))
                    y2 = y + int(math.sin(a) * (r + 50))
                    cv2.line(overlay, (x1, y1), (x2, y2), (0, 0, 255), 4)
                
                if np.random.random() > 0.5:
                    for _ in range(5):
                        particles.append(Particle(x, y, (50, 50, 255), 1.5))
                        
            elif label == "Right":  # LEFT hand = BLUE
                blue_pos = (x, y)
                r = 120
                t = time.time()
                
                # Vortex
                for i in range(25):
                    rad = int(r - (t * 150 + i * 20) % r)
                    if rad > 10:
                        alpha = rad / r
                        cv2.circle(overlay, blue_pos, rad, (int(255*alpha), int(150*alpha), 0), max(2, int(5*alpha)))
                
                # Core
                cv2.circle(overlay, blue_pos, 45, (255, 200, 0), -1)
                cv2.circle(overlay, blue_pos, 35, (255, 120, 0), -1)
                cv2.circle(overlay, blue_pos, 25, (180, 50, 0), -1)
                cv2.circle(overlay, blue_pos, 15, (50, 0, 0), -1)
                
                # Gravity lines
                for i in range(30):
                    a = t * -5 + i * math.pi / 15
                    x1 = x + int(math.cos(a) * (r + 60))
                    y1 = y + int(math.sin(a) * (r + 60))
                    x2 = x + int(math.cos(a) * r * 0.5)
                    y2 = y + int(math.sin(a) * r * 0.5)
                    cv2.line(overlay, (x1, y1), (x2, y2), (255, 120, 0), 2)
                
                if np.random.random() > 0.5:
                    for _ in range(5):
                        particles.append(Particle(x, y, (255, 150, 0), 1.0))
    
    # HOLLOW PURPLE
    if red_pos and blue_pos:
        dist = math.hypot(red_pos[0] - blue_pos[0], red_pos[1] - blue_pos[1])
        if dist < 350:
            mx, my = (red_pos[0] + blue_pos[0]) // 2, (red_pos[1] + blue_pos[1]) // 2
            t = time.time()
            
            # Massive sphere
            rad = int(150 + math.sin(t * 8) * 30)
            for i in range(25):
                r = rad + i * 10
                alpha = 1 - i/25
                cv2.circle(overlay, (mx, my), r, (int(255*alpha), 0, int(255*alpha)), max(2, int(8*alpha)))
            
            # Geometry
            hex_pts = []
            for i in range(6):
                a = t * 8 + i * math.pi / 3
                px = mx + int(math.cos(a) * rad * 1.8)
                py = my + int(math.sin(a) * rad * 1.8)
                hex_pts.append([px, py])
            cv2.polylines(overlay, [np.array(hex_pts, np.int32)], True, (255, 0, 255), 5)
            
            sq_pts = []
            for i in range(4):
                a = t * -10 + i * math.pi / 2
                px = mx + int(math.cos(a) * rad * 1.3)
                py = my + int(math.sin(a) * rad * 1.3)
                sq_pts.append([px, py])
            cv2.polylines(overlay, [np.array(sq_pts, np.int32)], True, (200, 0, 255), 5)
            
            # Core
            cv2.circle(overlay, (mx, my), 60, (255, 255, 255), -1)
            cv2.circle(overlay, (mx, my), 50, (255, 100, 255), -1)
            
            # BEAM
            angle = math.atan2(blue_pos[1] - red_pos[1], blue_pos[0] - red_pos[0])
            beam_len = 1200
            ex = mx + int(math.cos(angle) * beam_len)
            ey = my + int(math.sin(angle) * beam_len)
            
            for i in range(20):
                thick = max(5, 80 - i * 4)
                alpha = 1 - i/20
                c = (int(255*alpha), int(50*alpha), int(255*alpha))
                cv2.line(overlay, (mx, my), (ex, ey), c, thick)
            
            # Spiral
            for i in range(40):
                t_val = i / 40
                sx = mx + int(math.cos(angle) * beam_len * t_val)
                sy = my + int(math.sin(angle) * beam_len * t_val)
                spiral_a = t * 12 + t_val * math.pi * 6
                offset = 40
                ox = sx + int(math.cos(angle + math.pi/2 + spiral_a) * offset)
                oy = sy + int(math.sin(angle + math.pi/2 + spiral_a) * offset)
                cv2.circle(overlay, (ox, oy), 10, (255, 100, 255), -1)
            
            # Particles
            for _ in range(10):
                particles.append(Particle(mx, my, (255, 0, 255), 2.0))
            
            # Lightning
            if np.random.random() > 0.6:
                pts = [red_pos]
                for i in range(8):
                    t_val = (i + 1) / 9
                    px = int(red_pos[0] + (blue_pos[0] - red_pos[0]) * t_val)
                    py = int(red_pos[1] + (blue_pos[1] - red_pos[1]) * t_val)
                    if 0 < i < 8:
                        px += np.random.randint(-30, 30)
                        py += np.random.randint(-30, 30)
                    pts.append((px, py))
                pts.append(blue_pos)
                for i in range(len(pts)-1):
                    cv2.line(overlay, pts[i], pts[i+1], (255, 255, 255), 4)
    
    # Particles
    particles = [p for p in particles if p.update()]
    for p in particles:
        p.draw(overlay)
    
    # Bloom
    blurred = cv2.GaussianBlur(overlay, (31, 31), 0)
    overlay = cv2.addWeighted(overlay, 1.0, blurred, 1.5, 0)
    
    # Combine
    final = cv2.addWeighted(frame, 0.6, overlay, 1.3, 0)
    
    # FPS
    frame_times.append(time.time() - t_start)
    if len(frame_times) > 0:
        fps = int(1.0 / (sum(frame_times) / len(frame_times)))
    
    fps_color = (0, 255, 0) if fps >= 25 else (0, 200, 255) if fps >= 15 else (0, 0, 255)
    cv2.putText(final, f"FPS: {fps}", (15, 40), cv2.FONT_HERSHEY_DUPLEX, 1, fps_color, 2)
    
    if red_pos:
        cv2.putText(final, "RED: ACTIVE", (15, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    if blue_pos:
        cv2.putText(final, "BLUE: ACTIVE", (15, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 100, 0), 2)
    if red_pos and blue_pos and math.hypot(red_pos[0]-blue_pos[0], red_pos[1]-blue_pos[1]) < 350:
        cv2.putText(final, "HOLLOW PURPLE!", (15, 150), cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 0, 255), 3)
    
    cv2.putText(final, f"Particles: {len(particles)}", (15, h-50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    gpu = "CUDA" if hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0 else "CPU"
    cv2.putText(final, f"RTX 4060 | {gpu}", (15, h-15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    
    cv2.imshow("Gojo Satoru - Limitless", final)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
hands.close()
print("\n✓ Domain Closed")
