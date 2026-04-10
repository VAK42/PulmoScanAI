"""
Step 4: Train YOLOv8 on medical X-ray dataset.

Example:

python scripts/04_train.py \
    --config configs/vindr.yaml \
    --model yolov8m.pt \
    --imgsz 1024 \
    --batch 8 \
    --epochs 100
"""

import argparse
from pathlib import Path
import torch
from ultralytics import YOLO


def select_device(user_device):

    if user_device != "auto":
        return user_device

    if torch.cuda.is_available():
        return "0"

    return "cpu"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--config", default="configs/vindr.yaml")
    parser.add_argument("--model", default="yolov8m.pt")

    parser.add_argument("--imgsz", type=int, default=1024)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--epochs", type=int, default=100)

    parser.add_argument("--device", default="auto")

    parser.add_argument("--project", default="runs/vindr")
    parser.add_argument("--name", default="yolov8_nodule")

    parser.add_argument("--resume", action="store_true")

    args = parser.parse_args()

    device = select_device(args.device)

    print("\n" + "=" * 60)
    print("YOLO TRAINING CONFIG")
    print("=" * 60)
    print(f"Model     : {args.model}")
    print(f"Dataset   : {args.config}")
    print(f"Image size: {args.imgsz}")
    print(f"Batch     : {args.batch}")
    print(f"Epochs    : {args.epochs}")
    print(f"Device    : {device}")
    print("=" * 60 + "\n")

    if not Path(args.config).exists():
        raise FileNotFoundError(f"Dataset YAML not found: {args.config}")

    model = YOLO(args.model)

    model.train(

        data=args.config,
        imgsz=args.imgsz,
        epochs=args.epochs,
        batch=args.batch,
        device=0,

        # augment phù hợp X-ray
        degrees=2,
        translate=0.05,
        scale=0.1,
        shear=0.0,
        perspective=0.0,

        fliplr=0.5,
        flipud=0.0,

        mosaic=0.2,
        mixup=0.0,

        hsv_h=0.0,
        hsv_s=0.0,
        hsv_v=0.1,

        # training
        optimizer="AdamW",
        lr0=0.001,

        patience=100,
    )

    best = Path(args.project) / args.name / "weights" / "best.pt"

    print("\nTraining finished")
    print(f"Best weights saved at:\n{best}\n")


if __name__ == "__main__":
    main()