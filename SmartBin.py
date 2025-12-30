import cv2
import serial
import time
import numpy as np
from ultralytics import YOLO
from pygrabber.dshow_graph import FilterGraph
from pymongo import MongoClient
from datetime import datetime


CLASSES = ['cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash']

SERIAL_PORT = 'COM8'
BAUD_RATE = 115200

MODEL_PATH = 'model/best_1.pt'
TARGET_CAMERA = "USB2.0 HD UVC WebCam"

STABLE_TIME = 1.5
CONF_THRESHOLD = 0.65

MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "smartbin"
COLLECTION_NAME = "detections"


print("🔥 Loading YOLOv8 TrashNet CLASSIFIER...")
model = YOLO(MODEL_PATH)
print("✅ Model loaded!")


ser = None
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"📡 ESP32 connected on {SERIAL_PORT}")
except Exception as e:
    print("⚠️ ESP32 OFFLINE:", e)


mongo_client = None
collection = None

try:
    mongo_client = MongoClient(MONGO_URI)
    db = mongo_client[DB_NAME]
    collection = db[COLLECTION_NAME]
    print("🗄️ MongoDB connected")
except Exception as e:
    print("⚠️ MongoDB connection failed:", e)


def save_detection(class_id, confidence):
    if collection is None:
        return

    data = {
        "class_id": class_id,
        "class_name": CLASSES[class_id],
        "confidence": round(float(confidence), 3),
        "timestamp": datetime.utcnow(),
        "source": "smart_bin_cam_1"
    }

    try:
        collection.insert_one(data)
        print("📦 Saved to MongoDB:", data)
    except Exception as e:
        print("⚠️ MongoDB insert error:", e)


def get_camera_index_by_name(target_name):
    graph = FilterGraph()
    devices = graph.get_input_devices()

    for i, name in enumerate(devices):
        if target_name.lower() in name.lower():
            return i
    return 0


def open_camera_safe(index):
    backends = [cv2.CAP_MSMF, cv2.CAP_DSHOW, cv2.CAP_ANY]
    for backend in backends:
        cap = cv2.VideoCapture(index, backend)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            return cap
        cap.release()
    return None


background_frame = None
background_time = 0


def learn_background(frame):
    global background_frame, background_time
    if background_frame is None:
        background_frame = frame.copy()
        background_time = time.time()
    elif time.time() - background_time > 2.0:
        background_frame = frame.copy()
        background_time = time.time()


def is_background_change(frame):
    if background_frame is None:
        return True

    diff = cv2.absdiff(
        cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),
        cv2.cvtColor(background_frame, cv2.COLOR_BGR2GRAY)
    )

    return np.mean(diff) > 20


def smart_crop_stable(frame):
    if not is_background_change(frame):
        return None, None

    h, w = frame.shape[:2]
    zone = (w // 3, h // 3, w * 2 // 3, h * 2 // 3)

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (15, 15), 0)

    x1, y1, x2, y2 = zone
    roi = gray[y1:y2, x1:x2]

    if np.std(roi) < 30:
        return None, None

    crop = frame[y1:y2, x1:x2]
    crop = cv2.resize(crop, (224, 224))

    return crop, zone


def smart_bin_loop():
    global background_frame

    camera_index = get_camera_index_by_name(TARGET_CAMERA)
    cap = open_camera_safe(camera_index)

    if cap is None:
        print("❌ Camera failed to open")
        return

    print("🎥 SMART BIN RUNNING")

    class_history = []
    servo_active = False
    servo_end_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        now = time.time()

        if servo_active and now > servo_end_time:
            servo_active = False

        if not servo_active:
            learn_background(frame)

        crop, zone = smart_crop_stable(frame)

        try:
            if crop is not None:
                results = model(crop, verbose=False)

                if not results or results[0].probs is None:
                    continue

                probs = results[0].probs
                class_id = int(probs.top1)
                conf = float(probs.top1conf)

                if conf > CONF_THRESHOLD:
                    class_history.append((class_id, conf, now))
                    if len(class_history) > 10:
                        class_history.pop(0)

                    stable_class = class_history[0][0]
                    stable_time = now - class_history[0][2]

                    is_stable = (
                        stable_time >= STABLE_TIME and
                        all(c[0] == stable_class for c in class_history)
                    )

                    x1, y1, x2, y2 = zone
                    label = f"{CLASSES[class_id]} {conf:.1%}"

                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 4)
                    cv2.putText(
                        frame,
                        label,
                        (x1 + 10, y1 + 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        3
                    )

                    if is_stable and not servo_active:
                        print(f"🎯 STABLE: {label}")

                        save_detection(class_id, conf)

                        if ser and ser.is_open:
                            try:
                                ser.write(f"{class_id}\n".encode())
                            except Exception as e:
                                print("⚠️ Serial write error:", e)

                        servo_active = True
                        servo_end_time = now + STABLE_TIME
                        class_history.clear()

        except Exception as e:
            print("❌ DETECTION ERROR:", e)

        status = "SERVO ACTIVE" if servo_active else "WAITING"
        cv2.putText(
            frame,
            f"Status: {status}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        cv2.imshow("Smart Bin AI", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    if ser:
        ser.close()

    if mongo_client:
        mongo_client.close()


if __name__ == "__main__":
    smart_bin_loop()
