"""
Step 1: Convert VinDr-CXR DICOM files → PNG (Improved Version)

Usage:

python scripts/01_dicom_to_png.py \
    --dicom_dir data/vindr/train \
    --output_dir data/images_png/train \
    --split train \
    --size 1024 \
    --clahe

python scripts/01_dicom_to_png.py \
    --dicom_dir data/vindr/test \
    --output_dir data/images_png/test \
    --split test \
    --size 1024 \
    --clahe
"""

import argparse
from pathlib import Path

import numpy as np
import pydicom
import cv2
from PIL import Image
from tqdm import tqdm


def apply_clahe(img):
    """
    Apply CLAHE contrast enhancement (very useful for X-ray)
    """
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )
    return clahe.apply(img)


def dicom_to_png(dicom_path: Path, out_path: Path, size: int, use_clahe: bool) -> bool:
    try:

        ds = pydicom.dcmread(str(dicom_path))

        img = ds.pixel_array.astype(np.float32)

        # Fix inversion
        if hasattr(ds, "PhotometricInterpretation"):
            if ds.PhotometricInterpretation == "MONOCHROME1":
                img = img.max() - img

        # Normalize
        img -= img.min()

        if img.max() > 0:
            img /= img.max()

        img = (img * 255).astype(np.uint8)

        # CLAHE enhancement
        if use_clahe:
            img = apply_clahe(img)

        # Resize
        img = cv2.resize(
            img,
            (size, size),
            interpolation=cv2.INTER_AREA
        )

        Image.fromarray(img).save(out_path)

        return True

    except Exception as e:
        print(f"[WARN] Failed {dicom_path.name}: {e}")
        return False


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dicom_dir",
        required=True,
        help="Folder containing DICOM files"
    )

    parser.add_argument(
        "--output_dir",
        required=True,
        help="Output folder for PNG images"
    )

    parser.add_argument(
        "--size",
        type=int,
        default=1024,
        help="Output image size"
    )

    parser.add_argument(
        "--split",
        default="train",
        choices=["train", "test"]
    )

    parser.add_argument(
        "--clahe",
        action="store_true",
        help="Apply CLAHE contrast enhancement"
    )

    args = parser.parse_args()

    dicom_dir = Path(args.dicom_dir)
    out_dir = Path(args.output_dir)

    out_dir.mkdir(parents=True, exist_ok=True)

    dicom_files = sorted(
        list(dicom_dir.rglob("*.dicom")) +
        list(dicom_dir.rglob("*.dcm"))
    )

    print(f"Found {len(dicom_files)} DICOM files")
    print(f"Output folder: {out_dir}")

    ok = 0
    fail = 0

    for dcm in tqdm(dicom_files, desc=f"Converting {args.split}"):

        out_path = out_dir / (dcm.stem + ".png")

        if out_path.exists():
            ok += 1
            continue

        if dicom_to_png(
            dcm,
            out_path,
            args.size,
            args.clahe
        ):
            ok += 1
        else:
            fail += 1

    print("\n===== Conversion Finished =====")
    print(f"Success : {ok}")
    print(f"Failed  : {fail}")
    print(f"Saved to: {out_dir}")


if __name__ == "__main__":
    main()