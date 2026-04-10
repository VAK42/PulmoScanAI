"""
Step 6: Run inference on a single image or a folder.

Usage:
    # Single image
    python scripts/06_infer.py \
        --weights runs/vindr/yolov8_nodule/weights/best.pt \
        --source  /path/to/image.png \
        --conf    0.3

    # Folder of images
    python scripts/06_infer.py \
        --weights runs/vindr/yolov8_nodule/weights/best.pt \
        --source  /path/to/folder/ \
        --conf    0.3 \
        --save_dir results/
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from ultralytics import YOLO


def draw_boxes(img_bgr, boxes, scores, class_names, color=(0, 255, 0)):
    for box, score in zip(boxes, scores):
        x1, y1, x2, y2 = map(int, box)
        label = f"Nodule {score:.2f}"
        cv2.rectangle(img_bgr, (x1, y1), (x2, y2), color, 2)
        cv2.putText(img_bgr, label, (x1, max(y1 - 6, 0)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return img_bgr


def run_inference(weights, source, conf, iou, imgsz, device, save_dir):
    model = YOLO(weights)
    source = Path(source)
    save_dir = Path(save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)

    if source.is_file():
        images = [source]
    else:
        images = sorted(
            list(source.glob("*.png"))
            + list(source.glob("*.jpg"))
            + list(source.glob("*.jpeg"))
        )

    print(f"Running inference on {len(images)} image(s)...")

    for img_path in images:
        results = model.predict(
            str(img_path),
            conf=conf,
            iou=iou,
            imgsz=imgsz,
            device=device,
            verbose=False,
        )
        r = results[0]

        img = cv2.imread(str(img_path))
        if img is None:
            # Grayscale fallback
            from PIL import Image
            pil = Image.open(img_path).convert("RGB")
            img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

        n_det = 0
        if r.boxes is not None and len(r.boxes):
            boxes  = r.boxes.xyxy.cpu().numpy()
            scores = r.boxes.conf.cpu().numpy()
            n_det  = len(boxes)
            img    = draw_boxes(img, boxes, scores, model.names)

        out_path = save_dir / img_path.name
        cv2.imwrite(str(out_path), img)
        print(f"  {img_path.name}: {n_det} detection(s) → {out_path}")

    print(f"\n✅ Results saved to '{save_dir}'")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights",  required=True)
    parser.add_argument("--source",   required=True, help="Image file or folder")
    parser.add_argument("--conf",     type=float, default=0.25)
    parser.add_argument("--iou",      type=float, default=0.45)
    parser.add_argument("--imgsz",    type=int,   default=1024)
    parser.add_argument("--device",   default="0")
    parser.add_argument("--save_dir", default="results/")
    args = parser.parse_args()

    run_inference(
        args.weights, args.source,
        args.conf, args.iou, args.imgsz,
        args.device, args.save_dir,
    )


if __name__ == "__main__":
    main()
