import cv2
import mediapipe as mp
import numpy as np

print("Initiating 3D Volumetric Physics Engine...")
has_cuda = hasattr(cv2, "cuda") and cv2.cuda.getCudaEnabledDeviceCount() > 0
print(f"OpenCV CUDA enabled: {has_cuda}")

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7, max_num_hands=1)

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

ret, frame = cap.read()
h, w, _ = frame.shape
cx, cy = w // 2, h // 2  # Screen center
focal_length = 500.0     # Virtual camera lens

# 1. Generate a 3D Universe of 10,000 Particles
NUM_PARTICLES = 10000
# Random distributions for X, Y, and Z
particles = np.random.randn(NUM_PARTICLES, 3).astype(np.float32)
particles[:, 0] *= 800  # Spread X
particles[:, 1] *= 600  # Spread Y
particles[:, 2] = np.random.uniform(100, 1000, NUM_PARTICLES)  # Depth (Z) from 100 to 1000

# Store original positions so particles can "spring" back
origins = particles.copy()
velocities = np.zeros((NUM_PARTICLES, 3), dtype=np.float32)

print("Engine Online. Move your hand through the 3D grid. Cross Index and Middle finger to trigger the Singularity.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break
    
    frame = cv2.flip(frame, 1)
    if has_cuda:
        gpu_frame = cv2.cuda_GpuMat()
        gpu_frame.upload(frame)
        gpu_rgb = cv2.cuda.cvtColor(gpu_frame, cv2.COLOR_BGR2RGB)
        rgb_frame = gpu_rgb.download()
    else:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    # Deep space background
    overlay = np.zeros_like(frame)
    
    # 2. Physics Step: Particles naturally want to return to their origins
    spring_force = (origins - particles) * 0.05
    velocities += spring_force
    velocities *= 0.85 # Friction / Damping
    
    singularity_active = False

    if results.multi_hand_landmarks:
        lm = results.multi_hand_landmarks[0].landmark
        
        # Extract 3D Hand Coordinates (Map normalized X, Y, and Z to our 3D space)
        hand_x = (lm[9].x - 0.5) * w * 2   # Middle finger knuckle X
        hand_y = (lm[9].y - 0.5) * h * 2   # Middle finger knuckle Y
        hand_z = (lm[9].z * 1000) + 400    # Convert MediaPipe's relative Z to absolute depth
        
        # Trigger specific spatial anomalies based on finger distance
        idx_tip = lm[8]
        mid_tip = lm[12]
        finger_dist = np.sqrt((idx_tip.x - mid_tip.x)**2 + (idx_tip.y - mid_tip.y)**2)
        
        # If index and middle fingers are crossed/touching -> Domain Expansion
        if finger_dist < 0.03:
            singularity_active = True
            
            # Massive gravitational pull toward the hand's 3D coordinate
            dx = hand_x - particles[:, 0]
            dy = hand_y - particles[:, 1]
            dz = hand_z - particles[:, 2]
            
            dist_sq = dx**2 + dy**2 + dz**2 + 1.0 # Add 1 to prevent division by zero
            
            # Pull everything into a dense singularity
            pull_strength = 50000.0
            velocities[:, 0] += (dx / dist_sq) * pull_strength
            velocities[:, 1] += (dy / dist_sq) * pull_strength
            velocities[:, 2] += (dz / dist_sq) * pull_strength
            
            # Draw the singularity core
            screen_x = int((hand_x * focal_length) / (hand_z + focal_length) + cx)
            screen_y = int((hand_y * focal_length) / (hand_z + focal_length) + cy)
            cv2.circle(overlay, (screen_x, screen_y), 40, (255, 0, 255), -1) # Glowing Purple Core
            cv2.circle(overlay, (screen_x, screen_y), 60, (255, 255, 255), 2)
            
        else:
            # Standard 3D Collision: The hand repels particles volumetrically
            dx = particles[:, 0] - hand_x
            dy = particles[:, 1] - hand_y
            dz = particles[:, 2] - hand_z
            
            dist_sq = dx**2 + dy**2 + dz**2
            repel_radius_sq = 90000.0 # Interaction radius
            
            # Find particles inside the 3D sphere of the hand
            mask = dist_sq < repel_radius_sq
            
            # Push them away based on inverse square law
            force = (1.0 - (dist_sq[mask] / repel_radius_sq)) * 150.0
            velocities[mask, 0] += (dx[mask] / np.sqrt(dist_sq[mask])) * force
            velocities[mask, 1] += (dy[mask] / np.sqrt(dist_sq[mask])) * force
            velocities[mask, 2] += (dz[mask] / np.sqrt(dist_sq[mask])) * force

    # Apply velocities to particles
    particles += velocities

    # 3. 3D to 2D Projection Step (Vectorized for maximum speed)
    # Avoid division by zero by clipping Z
    z_safe = np.clip(particles[:, 2], 1.0, 5000.0)
    
    # Apply the projection matrix formula
    proj_x = ((particles[:, 0] * focal_length) / (z_safe + focal_length)) + cx
    proj_y = ((particles[:, 1] * focal_length) / (z_safe + focal_length)) + cy
    
    # Filter particles that are currently visible on screen
    valid_idx = (proj_x >= 0) & (proj_x < w) & (proj_y >= 0) & (proj_y < h)
    
    proj_x = proj_x[valid_idx].astype(np.int32)
    proj_y = proj_y[valid_idx].astype(np.int32)
    z_valid = z_safe[valid_idx]
    
    # 4. Render Step: Calculate depth-based color and size
    # Particles closer to the camera are larger and brighter
    sizes = np.clip((focal_length / z_valid) * 2, 0, 4).astype(np.int32)
    
    # Set colors: If singularity is active, particles turn purple. Otherwise, cyan/blue depth map.
    for i in range(len(proj_x)):
        px, py, size, pz = proj_x[i], proj_y[i], sizes[i], z_valid[i]
        
        if singularity_active:
            # Volatile Purple energy
            color = (255, int(pz % 100), 255) 
        else:
            # Depth mapping: close is white/cyan, far is dark blue
            intensity = int(np.clip(255 - (pz / 4), 50, 255))
            color = (intensity, intensity, 0) # BGR Cyan
            
        # Draw the particle as a tiny rectangle (faster than cv2.circle for 10,000 objects)
        overlay[py:py+size, px:px+size] = color

    # Final Composite: Screen-space inversion if the Singularity is active
    if singularity_active:
        # Invert the background colors of the room to sell the "Domain" effect
        if has_cuda:
            gpu_frame = cv2.cuda_GpuMat()
            gpu_frame.upload(frame)
            gpu_inv = cv2.cuda.bitwise_not(gpu_frame)
            frame = gpu_inv.download()
        else:
            frame = cv2.bitwise_not(frame)
        final_output = cv2.addWeighted(frame, 0.4, overlay, 1.0, 0)
    else:
        final_output = cv2.addWeighted(frame, 0.3, overlay, 1.0, 0)
        
    cv2.putText(final_output, "3D DOMAIN ENGINE", (20, 40), cv2.FONT_HERSHEY_DUPLEX, 1, (255, 255, 255), 2)

    cv2.imshow("3D Volumetric Engine", final_output)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()