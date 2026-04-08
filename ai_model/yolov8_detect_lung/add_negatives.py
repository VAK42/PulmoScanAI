# add_negatives.py
import SimpleITK as sitk
import numpy as np
import cv2
import random
from pathlib import Path
from tqdm import tqdm

# ============================================================
# CONFIG
# ============================================================
LUNA16_ROOT = "/media/truong/01DBB45ECE0C4E00/dl/data_luna"
OUTPUT_DIR  = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset"
IMG_SIZE    = 512
NEG_RATIO   = 1.0   # 1 negative slice cho mỗi 1 positive slice

# ============================================================
# Đọc danh sách series đã có trong dataset
# ============================================================
def normalize_hu(image, min_hu=-1200, max_hu=600):
    image = np.clip(image, min_hu, max_hu)
    image = (image - min_hu) / (max_hu - min_hu)
    return (image * 255).astype(np.uint8)

# Map seriesuid → mhd path
uid_to_path = {}
for mhd_file in Path(LUNA16_ROOT).rglob("*.mhd"):
    uid_to_path[mhd_file.stem] = str(mhd_file)

# Lấy danh sách uid đã được save (từ tên file ảnh)
# Filename format: {uid}_{slice_idx:04d}.jpg
existing_uids = set()
for split in ["train", "val"]:
    for img_file in Path(f"{OUTPUT_DIR}/images/{split}").glob("*.jpg"):
        # uid là tất cả trừ phần _NNNN cuối
        parts = img_file.stem.rsplit("_", 1)
        if len(parts) == 2:
            existing_uids.add(parts[0])

print(f"Series có trong dataset: {len(existing_uids)}")

# ============================================================
# Với mỗi series, tìm positive slices rồi sample negative
# ============================================================
saved_neg = 0

for uid in tqdm(existing_uids, desc="Adding negatives"):
    if uid not in uid_to_path:
        continue

    # Xác định split dựa theo file đã có
    train_files = list(Path(f"{OUTPUT_DIR}/images/train").glob(f"{uid}_*.jpg"))
    val_files   = list(Path(f"{OUTPUT_DIR}/images/val").glob(f"{uid}_*.jpg"))
    split = "val" if val_files and not train_files else "train"

    # Lấy positive slice indices từ tên file
    pos_files = train_files + val_files
    positive_slices = set()
    for f in pos_files:
        try:
            s_idx = int(f.stem.rsplit("_", 1)[1])
            positive_slices.add(s_idx)
        except ValueError:
            continue

    if not positive_slices:
        continue

    # Load CT volume
    try:
        itk_image = sitk.ReadImage(uid_to_path[uid])
        ct_array  = sitk.GetArrayFromImage(itk_image)
    except Exception as e:
        print(f"Lỗi đọc {uid}: {e}")
        continue

    Z = ct_array.shape[0]

    # Pool các slice không có nodule
    all_slices    = set(range(Z))
    negative_pool = list(all_slices - positive_slices)

    if not negative_pool:
        continue

    # Sample negative
    n_neg = max(1, int(len(positive_slices) * NEG_RATIO))
    selected = random.sample(negative_pool, min(n_neg, len(negative_pool)))

    for s_idx in selected:
        slice_2d  = ct_array[s_idx]
        slice_u8  = normalize_hu(slice_2d)
        slice_rgb = cv2.cvtColor(slice_u8, cv2.COLOR_GRAY2BGR)
        slice_rgb = cv2.resize(slice_rgb, (IMG_SIZE, IMG_SIZE))

        fname = f"{uid}_{s_idx:04d}_neg"

        cv2.imwrite(
            f"{OUTPUT_DIR}/images/{split}/{fname}.jpg",
            slice_rgb,
            [cv2.IMWRITE_JPEG_QUALITY, 95]
        )

        # Label rỗng = no object
        open(f"{OUTPUT_DIR}/labels/{split}/{fname}.txt", "w").close()

        saved_neg += 1

print(f"\nDone! Saved {saved_neg} negative slices")

# Thống kê cuối
for split in ["train", "val"]:
    total = len(list(Path(f"{OUTPUT_DIR}/images/{split}").glob("*.jpg")))
    neg   = len(list(Path(f"{OUTPUT_DIR}/images/{split}").glob("*_neg.jpg")))
    pos   = total - neg
    print(f"[{split}] total={total} | positive={pos} | negative={neg}")
