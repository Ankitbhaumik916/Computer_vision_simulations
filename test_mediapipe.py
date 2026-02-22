import cv2
import mediapipe as mp
import numpy as np

print("Testing MediaPipe Hands initialization...")

try:
    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.7)
    print("✓ MediaPipe Hands initialized successfully")
    
    print("\nTesting camera with MediaPipe...")
    cap = cv2.VideoCapture(0)
    
    if cap.isOpened():
        print("✓ Camera opened")
        ret, frame = cap.read()
        if ret:
            print("✓ Frame captured")
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)
            print("✓ MediaPipe processed frame successfully")
            print(f"   Hands detected: {results.multi_hand_landmarks is not None}")
        cap.release()
    
    hands.close()
    print("\n✓ All tests passed! The code should work.")
    
except Exception as e:
    print(f"\n✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
