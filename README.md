# Computer Vision Simulations

A collection of real-time computer vision demos built with Python, OpenCV, and MediaPipe. Includes multiple VFX scripts plus a WebGL pipeline that streams hand landmarks to a Three.js particle engine.

## Requirements
- Python 3.10+
- Webcam
- Node.js 18+ (for the WebGL frontend)

## Install (Python)
```bash
pip install mediapipe opencv-python numpy websockets
```

## Scripts
- `1.py` - Hand tracking with neon trail + magic shield effect
- `2.py` - Advanced convergence VFX with particles
- `3.py` - Spatial anomaly / black hole distortion effect
- `4.py` - Real-time fluid simulation controlled by fingers
- `5.py` - 3D volumetric particle field with hand interaction
- `gojo_satoru.py` - Gojo-inspired Red/Blue/Hollow Purple VFX
- `ml_server.py` - WebSocket server that streams hand landmarks (for WebGL)

## Run a Python demo
```bash
python 1.py
```
Press `q` to quit any demo.

## WebGL pipeline (GPU-accelerated rendering)
1) Start the ML server:
```bash
python ml_server.py
```
2) Start the frontend:
```bash
cd vfx-engine
npm install
npm run dev
```
3) Open http://localhost:5173

The browser uses WebGL (Three.js) to render a large particle field and reacts to the streamed hand landmark data.

## Notes
- MediaPipe uses a CPU-optimized TFLite backend by default.
- For best performance, close other camera apps before running the demos.
