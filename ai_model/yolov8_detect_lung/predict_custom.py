import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO

MODEL_PATH = "runs/detect/runs/luna16/yolov8m_nodule2/weights/best.pt"
INPUT_DIR  = "/home/truong/Downloads/data_ctphoi_jpg/0004"
OUTPUT_DIR = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/runs/preview/custom_results"
FILE_EXT   = ".jpg"
CONF       = 0.25

model = YOLO(MODEL_PATH)

def parse_detections(result, orig_h, orig_w):
    nodules = []
    boxes = result.boxes
    if boxes is None or len(boxes) == 0:
        return nodules
    for box in boxes:
        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
        conf = float(box.conf[0])
        sx, sy = orig_w / 512, orig_h / 512
        x1, x2 = x1 * sx, x2 * sx
        y1, y2 = y1 * sy, y2 * sy
        nodules.append({
            "x1": int(x1), "y1": int(y1),
            "x2": int(x2), "y2": int(y2),
            "cx": int((x1+x2)/2), "cy": int((y1+y2)/2),
            "confidence": round(conf, 3),
        })
    return nodules

def draw_detections(image, nodules):
    vis = image.copy()
    for i, nod in enumerate(nodules):
        color = (0, 255, 0) if nod["confidence"] > 0.5 else (0, 165, 255)
        cv2.rectangle(vis, (nod["x1"], nod["y1"]), (nod["x2"], nod["y2"]), color, 2)
        label = f"nodule {i+1}: {nod['confidence']:.0%}"
        cv2.putText(vis, label, (nod["x1"], nod["y1"] - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    return vis

# ── Main ──
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
files = list(Path(INPUT_DIR).glob(f"*{FILE_EXT}"))
print(f"Found {len(files)} files")

all_results = []
for fpath in files:
    img = cv2.imread(str(fpath))
    if img is None:
        continue

    orig_h, orig_w = img.shape[:2]
    result  = model.predict(img, conf=CONF, iou=0.4, imgsz=512, verbose=False)[0]
    nodules = parse_detections(result, orig_h, orig_w)

    vis = draw_detections(img, nodules)
    cv2.imwrite(str(Path(OUTPUT_DIR) / fpath.name), vis)

    if nodules:
        print(f"{fpath.name}: {len(nodules)} nodule(s) | "
              f"conf: {[n['confidence'] for n in nodules]}")

    all_results.append({"file": fpath.name, "n_nodules": len(nodules)})

total = sum(r["n_nodules"] for r in all_results)
print(f"\nDone! {len(files)} images | {total} nodules detected")
print(f"Results saved → {OUTPUT_DIR}")
