# offline_augment.py — generate augmented dataset trước khi train
import cv2
import numpy as np
from pathlib import Path
from tqdm import tqdm
from augmentation import get_train_transforms
from mixup import mixup_images, cutmix_images, nodule_copy_paste
import random

SRC_IMAGES = Path("/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset/images/train")
SRC_LABELS = Path("/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset/labels/train")
AUG_IMAGES = Path("/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_augmented/images/train")
AUG_LABELS = Path("/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_augmented/labels/train")
AUG_IMAGES.mkdir(parents=True, exist_ok=True)
AUG_LABELS.mkdir(parents=True, exist_ok=True)

AUGMENT_FACTOR = 3   # mỗi ảnh gốc → 3 ảnh augmented

transform = get_train_transforms(512)
all_images = sorted(SRC_IMAGES.glob("*.jpg"))


def load_sample(img_path, lbl_path):
    img = cv2.imread(str(img_path))
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    boxes, labels = [], []
    if lbl_path.exists():
        for line in lbl_path.read_text().strip().split("\n"):
            if line:
                p = list(map(float, line.split()))
                labels.append(int(p[0]))
                boxes.append(p[1:])
    return img, boxes, labels


def save_sample(img, boxes, labels, out_img_path, out_lbl_path):
    img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    cv2.imwrite(str(out_img_path), img_bgr)
    with open(out_lbl_path, "w") as f:
        for cls, box in zip(labels, boxes):
            f.write(f"{cls} {' '.join(f'{v:.6f}' for v in box)}\n")


for img_path in tqdm(all_images, desc="Augmenting"):
    lbl_path = SRC_LABELS / (img_path.stem + ".txt")
    img, boxes, labels = load_sample(img_path, lbl_path)

    for aug_idx in range(AUGMENT_FACTOR):
        cur_img    = img.copy()
        cur_boxes  = [list(b) for b in boxes]
        cur_labels = list(labels)

        # Random mixup strategy
        r = random.random()
        rand_path = random.choice(all_images)
        rand_lbl  = SRC_LABELS / (rand_path.stem + ".txt")
        img2, boxes2, _ = load_sample(rand_path, rand_lbl)

        boxes1_full = [[0] + b for b in cur_boxes]
        boxes2_full = [[0] + b for b in boxes2]

        if r < 0.25 and boxes2:
            cur_img, merged = mixup_images(cur_img, boxes1_full, img2, boxes2_full)
            cur_boxes  = [b[1:] for b in merged]
            cur_labels = [int(b[0]) for b in merged]
        elif r < 0.45 and boxes2:
            cur_img, merged = cutmix_images(cur_img, boxes1_full, img2, boxes2_full)
            cur_boxes  = [b[1:] for b in merged]
            cur_labels = [int(b[0]) for b in merged]
        elif r < 0.65 and boxes2:
            cur_img, merged = nodule_copy_paste(cur_img, boxes1_full, img2, boxes2_full)
            cur_boxes  = [b[1:] for b in merged]
            cur_labels = [int(b[0]) for b in merged]

        # Albumentations
        if cur_boxes:
            t = transform(image=cur_img, bboxes=cur_boxes, class_labels=cur_labels)
        else:
            t = transform(image=cur_img, bboxes=[], class_labels=[])

        fname = f"{img_path.stem}_aug{aug_idx}"
        save_sample(
            t["image"], t["bboxes"], t["class_labels"],
            AUG_IMAGES / f"{fname}.jpg",
            AUG_LABELS / f"{fname}.txt",
        )




## Tóm tắt chiến lược

# Training data
#      │
#      ├─ [30%] Mixup      → blend 2 slice → nodule soft boundary
#      ├─ [20%] CutMix     → paste vùng CT → nodule sắc nét hơn  
#      ├─ [30%] CopyPaste  → copy nodule nhỏ → tăng rare cases
#      └─ [20%] No mix     → giữ ảnh gốc
#             │
#             ▼
#      Albumentations
#      ├─ Flip H/V
#      ├─ Rotate ±20°
#      ├─ LungWindowJitter   (scanner variation)
#      ├─ GaussianNoiseCT    (dose variation)
#      ├─ CLAHE              (enhance nodule contrast)
#      └─ CoarseDropout      (robustness)

