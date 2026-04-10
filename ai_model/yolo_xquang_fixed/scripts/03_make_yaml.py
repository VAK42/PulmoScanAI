"""
Step 3: Generate dataset.yaml for YOLO training

Example:

python scripts/03_make_yaml.py \
    --data_dir data/vindr_yolo \
    --classes "Nodule/Mass" \
    --output configs/vindr.yaml
"""

import argparse
from pathlib import Path
import yaml


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--data_dir",
        required=True,
        help="Root YOLO dataset directory"
    )

    parser.add_argument(
        "--classes",
        nargs="+",
        default=["Nodule/Mass"],
        help="Class names"
    )

    parser.add_argument(
        "--output",
        default="configs/dataset.yaml"
    )

    args = parser.parse_args()

    data_dir = Path(args.data_dir).resolve()

    train_dir = data_dir / "images" / "train"
    val_dir = data_dir / "images" / "val"

    if not train_dir.exists():
        raise ValueError(f"Train folder not found: {train_dir}")

    if not val_dir.exists():
        print("[WARN] val folder not found, using train as val")
        val_dir = train_dir

    cfg = {
        "path": str(data_dir),
        "train": "images/train",
        "val": "images/val",
        "nc": len(args.classes),
        "names": args.classes,
    }

    out_path = Path(args.output)

    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, "w") as f:
        yaml.dump(cfg, f, sort_keys=False)

    print("\n===== YAML CREATED =====")
    print(f"Saved → {out_path}")
    print("\nContent:\n")
    print(yaml.dump(cfg, sort_keys=False))


if __name__ == "__main__":
    main()