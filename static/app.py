import argparse
import threading
import time
from collections import defaultdict

import cv2
from flask import Flask, Response, jsonify, render_template, request
from ultralytics import YOLO

app = Flask(__name__)
MODEL_NAME = "yolo11n.pt"
model = None
model_lock = threading.Lock()
latest_detections = defaultdict(list)
latest_frames = {}
capture_threads = {}
capture_lock = threading.Lock()
ai_enabled_by_ip = defaultdict(lambda: True)


def get_model():
    global model
    if model is None:
        with model_lock:
            if model is None:
                print("Loading YOLO11n model. First run may download model weights...")
                model = YOLO(MODEL_NAME)
                print("AI model ready.")
    return model


class CameraWorker:
    def __init__(self, ip):
        self.ip = ip
        self.url = f"http://{ip}:81/stream"
        self.frame = None
        self.jpeg = None
        self.objects = []
        self.running = True
        self.last_error = ""
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        cap = cv2.VideoCapture(self.url)
        # Ask OpenCV for a small buffer to reduce delay where supported.
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not cap.isOpened():
            self.last_error = f"Cannot open {self.url}"
            self.running = False
            return

        last_inference = 0.0
        while self.running:
            ok, frame = cap.read()
            if not ok:
                self.last_error = "Waiting for camera frames..."
                time.sleep(0.15)
                continue

            display = frame
            now = time.time()
            if ai_enabled_by_ip[self.ip] and now - last_inference >= 0.20:
                try:
                    yolo = get_model()
                    results = yolo.predict(frame, imgsz=320, conf=0.30, verbose=False)
                    result = results[0]
                    display = result.plot()
                    found = []
                    if result.boxes is not None:
                        for box in result.boxes:
                            cls_id = int(box.cls[0].item())
                            confidence = float(box.conf[0].item())
                            found.append({
                                "name": yolo.names.get(cls_id, str(cls_id)),
                                "confidence": round(confidence, 3)
                            })
                    self.objects = found
                    last_inference = now
                except Exception as exc:
                    self.last_error = f"AI error: {exc}"

            # Smaller JPEG improves local dashboard responsiveness.
            height, width = display.shape[:2]
            if width > 640:
                new_height = int(height * (640 / width))
                display = cv2.resize(display, (640, new_height))
            ok, encoded = cv2.imencode(".jpg", display, [cv2.IMWRITE_JPEG_QUALITY, 75])
            if ok:
                self.jpeg = encoded.tobytes()
                self.frame = frame
        cap.release()

    def stop(self):
        self.running = False


def get_worker(ip):
    with capture_lock:
        worker = capture_threads.get(ip)
        if worker is None or not worker.running:
            worker = CameraWorker(ip)
            capture_threads[ip] = worker
        return worker


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/connect")
def connect():
    ip = request.args.get("ip", "").strip()
    if not ip or any(ch not in "0123456789." for ch in ip):
        return jsonify(ok=False, error="Enter a valid local IPv4 address, such as 10.137.251.10."), 400
    ai_enabled_by_ip[ip] = request.args.get("ai", "1") == "1"
    worker = get_worker(ip)
    time.sleep(0.35)
    if worker.jpeg is None and not worker.running:
        return jsonify(ok=False, error=worker.last_error or "Camera connection failed."), 502
    return jsonify(ok=True)


@app.route("/api/detections")
def detections():
    ip = request.args.get("ip", "").strip()
    worker = capture_threads.get(ip)
    if worker is None:
        return jsonify(objects=[], ai_enabled=False)
    return jsonify(objects=worker.objects, ai_enabled=ai_enabled_by_ip[ip])


@app.route("/video_feed")
def video_feed():
    ip = request.args.get("ip", "").strip()
    if not ip:
        return "Missing camera IP", 400
    ai_enabled_by_ip[ip] = request.args.get("ai", "1") == "1"
    worker = get_worker(ip)

    def generate():
        while True:
            frame = worker.jpeg
            if frame is not None:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n")
            elif not worker.running:
                break
            time.sleep(0.04)

    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Smoothie Bot local AI dashboard")
    parser.add_argument("--host", default="127.0.0.1", help="Use 127.0.0.1 for this laptop only")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    print(f"Open http://127.0.0.1:{args.port} in your laptop browser.")
    app.run(host=args.host, port=args.port, threaded=True, debug=False)
