# prepare_luna16.py
import SimpleITK as sitk
import numpy as np
import pandas as pd
import cv2
import os
from pathlib import Path
from tqdm import tqdm

# ============================================================
# CONFIG
# ============================================================
LUNA16_ROOT   = "/media/truong/01DBB45ECE0C4E00/dl/data_luna"
OUTPUT_DIR    = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset"
SLICE_CONTEXT = 0
MIN_DIAM_MM   = 3.0
IMG_SIZE      = 512

# ============================================================
# STEP 1: Load annotations
# ============================================================
annots = pd.read_csv(f"{LUNA16_ROOT}/annotations.csv")
print(f"Total nodules: {len(annots)}")

# Map seriesuid → file path (rglob để tìm nested folder)
uid_to_path = {}
for mhd_file in Path(LUNA16_ROOT).rglob("*.mhd"):
    uid_to_path[mhd_file.stem] = str(mhd_file)

print(f"Found {len(uid_to_path)} CT series")

# ============================================================
# STEP 2: Hàm convert coordinate
# ============================================================
def world_to_voxel(coord_world, origin, spacing):
    return np.round((coord_world - origin) / spacing).astype(int)

def normalize_hu(image, min_hu=-1200, max_hu=600):
    image = np.clip(image, min_hu, max_hu)
    image = (image - min_hu) / (max_hu - min_hu)
    return (image * 255).astype(np.uint8)

# ============================================================
# STEP 3: Tạo dataset
# ============================================================
os.makedirs(f"{OUTPUT_DIR}/images/train", exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/images/val",   exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/labels/train", exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/labels/val",   exist_ok=True)

grouped    = annots.groupby("seriesuid")
skip_count = 0
saved_count = 0

for uid, nodules in tqdm(grouped, desc="Processing CT series"):
    if uid not in uid_to_path:
        skip_count += 1
        continue

    itk_image = sitk.ReadImage(uid_to_path[uid])
    ct_array  = sitk.GetArrayFromImage(itk_image)  # (Z, Y, X)
    origin    = np.array(itk_image.GetOrigin())
    spacing   = np.array(itk_image.GetSpacing())
    Z, H, W   = ct_array.shape

    slice_to_boxes = {}

    for _, row in nodules.iterrows():
        if row["diameter_mm"] < MIN_DIAM_MM:
            continue

        coord_world = np.array([row["coordX"], row["coordY"], row["coordZ"]])
        voxel       = world_to_voxel(coord_world, origin, spacing)
        vx, vy, vz  = voxel[0], voxel[1], voxel[2]

        if not (0 <= vz < Z and 0 <= vy < H and 0 <= vx < W):
            continue

        diam_px_x = row["diameter_mm"] / spacing[0]
        diam_px_y = row["diameter_mm"] / spacing[1]
        scale_x   = IMG_SIZE / W
        scale_y   = IMG_SIZE / H

        cx = np.clip((vx * scale_x) / IMG_SIZE, 0, 1)
        cy = np.clip((vy * scale_y) / IMG_SIZE, 0, 1)
        bw = np.clip((diam_px_x * scale_x) / IMG_SIZE, 0.005, 1)
        bh = np.clip((diam_px_y * scale_y) / IMG_SIZE, 0.005, 1)

        for dz in range(-SLICE_CONTEXT, SLICE_CONTEXT + 1):
            s_idx = vz + dz
            if 0 <= s_idx < Z:
                if s_idx not in slice_to_boxes:
                    slice_to_boxes[s_idx] = []
                slice_to_boxes[s_idx].append(f"0 {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")

    split = "val" if np.random.rand() < 0.2 else "train"

    for s_idx, boxes in slice_to_boxes.items():
        slice_2d  = ct_array[s_idx]
        slice_u8  = normalize_hu(slice_2d)
        slice_rgb = cv2.cvtColor(slice_u8, cv2.COLOR_GRAY2BGR)
        slice_rgb = cv2.resize(slice_rgb, (IMG_SIZE, IMG_SIZE))

        fname = f"{uid}_{s_idx:04d}"

        cv2.imwrite(
            f"{OUTPUT_DIR}/images/{split}/{fname}.jpg",
            slice_rgb,
            [cv2.IMWRITE_JPEG_QUALITY, 95]
        )

        with open(f"{OUTPUT_DIR}/labels/{split}/{fname}.txt", "w") as f:
            f.write("\n".join(boxes))

        saved_count += 1

print(f"\nDone! Saved: {saved_count} slices | Skipped series: {skip_count}")
