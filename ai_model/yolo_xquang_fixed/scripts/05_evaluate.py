import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from ultralytics import YOLO
from tqdm import tqdm


def iou(a, b):

    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)

    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)

    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)

    union = area_a + area_b - inter

    return inter / union if union > 0 else 0


def compute_froc(pred_boxes, pred_scores, gt_boxes, iou_thr=0.1):

    all_scores = []
    all_tp = []
    all_fp = []

    n_gt = sum(len(g) for g in gt_boxes)
    n_img = len(pred_boxes)

    for pb, ps, gb in zip(pred_boxes, pred_scores, gt_boxes):

        matched = set()

        for score, box in sorted(zip(ps, pb), key=lambda x: -x[0]):

            hit = False

            for i, g in enumerate(gb):

                if i in matched:
                    continue

                if iou(box, g) >= iou_thr:
                    matched.add(i)
                    hit = True
                    break

            all_scores.append(score)
            all_tp.append(int(hit))
            all_fp.append(int(not hit))

    if len(all_scores) == 0:
        return np.array([0]), np.array([0])

    order = np.argsort(-np.array(all_scores))

    tp = np.cumsum(np.array(all_tp)[order])
    fp = np.cumsum(np.array(all_fp)[order])

    sens = tp / max(n_gt, 1)
    fps = fp / max(n_img, 1)

    return fps, sens


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--weights", required=True)
    parser.add_argument("--config", default="configs/vindr.yaml")
    parser.add_argument("--imgsz", type=int, default=1024)
    parser.add_argument("--conf", type=float, default=0.001)
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--device", default="0")

    args = parser.parse_args()

    model = YOLO(args.weights)

    print("\nRunning YOLO validation...")

    metrics = model.val(
        data=args.config,
        imgsz=args.imgsz,
        conf=args.conf,
        iou=args.iou,
        device=args.device,
        plots=True,
    )

    print("\n===== YOLO METRICS =====")

    print("mAP50     :", metrics.box.map50)
    print("mAP50-95  :", metrics.box.map)
    print("Precision :", metrics.box.mp)
    print("Recall    :", metrics.box.mr)

    # Load dataset paths
    import yaml

    with open(args.config) as f:
        cfg = yaml.safe_load(f)

    val_img_dir = Path(cfg["path"]) / cfg["val"]
    val_label_dir = Path(cfg["path"]) / cfg["val"].replace("images", "labels")

    images = sorted(list(val_img_dir.glob("*.png")) +
                    list(val_img_dir.glob("*.jpg")) +
                    list(val_img_dir.glob("*.jpeg")))

    pred_boxes = []
    pred_scores = []
    gt_boxes = []

    print("\nRunning predictions...")

    results = model.predict(
        source=[str(p) for p in images],
        imgsz=args.imgsz,
        conf=args.conf,
        iou=args.iou,
        device=args.device,
        verbose=False
    )

    for img_path, r in tqdm(list(zip(images, results))):

        # predictions
        if r.boxes is not None and len(r.boxes):

            boxes = r.boxes.xyxy.cpu().numpy()
            scores = r.boxes.conf.cpu().numpy()

        else:
            boxes = np.zeros((0, 4))
            scores = np.zeros(0)

        pred_boxes.append(boxes)
        pred_scores.append(scores)

        # ground truth
        label_file = val_label_dir / (img_path.stem + ".txt")

        gts = []

        if label_file.exists() and label_file.stat().st_size > 0:

            from PIL import Image

            W, H = Image.open(img_path).size

            for line in label_file.read_text().splitlines():

                cls, xc, yc, bw, bh = map(float, line.split())

                x1 = (xc - bw/2) * W
                y1 = (yc - bh/2) * H
                x2 = (xc + bw/2) * W
                y2 = (yc + bh/2) * H

                gts.append([x1, y1, x2, y2])

        gt_boxes.append(np.array(gts) if gts else np.zeros((0, 4)))

    print("\nComputing FROC...")

    fps, sens = compute_froc(pred_boxes, pred_scores, gt_boxes)

    for fp in [0.125, 0.25, 0.5, 1, 2, 4]:

        idx = np.searchsorted(fps, fp)

        if idx < len(sens):
            print(f"Sensitivity @ {fp} FP/image :", sens[idx])

    plt.figure()

    plt.plot(fps, sens)

    plt.xlabel("False Positives / Image")
    plt.ylabel("Sensitivity")

    plt.title("FROC Curve")

    plt.xlim(0, 8)
    plt.ylim(0, 1)

    plt.grid(True)

    save_path = Path(args.weights).parent.parent / "froc_curve.png"

    plt.savefig(save_path, dpi=150)

    print("\nFROC saved to:", save_path)


if __name__ == "__main__":
    main()