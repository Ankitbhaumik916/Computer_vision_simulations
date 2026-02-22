import cv2

print("Testing camera access...")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ERROR: Cannot open camera!")
    print("Trying camera index 1...")
    cap = cv2.VideoCapture(1)
    
if cap.isOpened():
    print("SUCCESS: Camera opened!")
    ret, frame = cap.read()
    if ret:
        print(f"Frame captured successfully! Resolution: {frame.shape[1]}x{frame.shape[0]}")
    else:
        print("ERROR: Cannot read frame from camera")
    cap.release()
else:
    print("ERROR: No camera detected at index 0 or 1")
