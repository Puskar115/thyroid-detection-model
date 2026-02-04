import cv2
import numpy as np
import requests
from io import BytesIO


def analyze_image_from_url(url):
    """
    Downloads an image and returns a Severity Score (0-100)
    based on visual disaster signatures (Fire, Chaos, Flood).
    """
    if not url:
        return 0

    try:
        # 1. Download Image to Memory
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return 0

        # Convert to OpenCV Format
        arr = np.asarray(bytearray(resp.content), dtype=np.uint8)
        img = cv2.imdecode(arr, -1)
        if img is None:
            return 0

        # Resize for speed
        img = cv2.resize(img, (320, 240))
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

        # --- A. FIRE DETECTION (Color Thresholding) ---
        # Fire is usually bright Red, Orange, Yellow
        lower_fire = np.array([0, 100, 100])
        upper_fire = np.array([30, 255, 255])  # Covers Red-Yellow-Orange range
        mask_fire = cv2.inRange(hsv, lower_fire, upper_fire)
        fire_pixels = cv2.countNonZero(mask_fire)
        total_pixels = img.shape[0] * img.shape[1]
        fire_ratio = fire_pixels / total_pixels

        # --- B. CHAOS/RUBBLE DETECTION (Edge Density) ---
        # Disaster scenes (rubble, floods) have high texture/edges
        edges = cv2.Canny(img, 100, 200)
        edge_pixels = cv2.countNonZero(edges)
        edge_ratio = edge_pixels / total_pixels

        # --- CALCULATION ---
        severity = 0

        # 1. Fire Score (If > 5% of image is fire color, it's critical)
        if fire_ratio > 0.05:
            severity = min(100, 50 + (fire_ratio * 500))  # Scales up quickly
            return int(severity)

        # 2. Chaos Score (High edges = debris/flood churn)
        # Normal image edge ratio is ~0.05. Disaster is ~0.15+
        if edge_ratio > 0.15:
            severity = min(90, 40 + (edge_ratio * 300))

        return int(severity)

    except Exception as e:
        print(f"CV Error: {e}")
        return 0
