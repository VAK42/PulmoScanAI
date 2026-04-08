# mixup.py
import cv2
import numpy as np
import random
from pathlib import Path
from typing import List, Tuple


def load_sample(img_path: str, lbl_path: str):
    """Load ảnh và parse YOLO label"""
    img = cv2.imread(img_path)
    boxes = []
    if Path(lbl_path).exists():
        with open(lbl_path) as f:
            for line in f.read().strip().split("\n"):
                if line:
                    parts = list(map(float, line.split()))
                    boxes.append(parts)  # [class, cx, cy, w, h]
    return img, boxes


# ============================================================
# MIXUP VARIANTS
# ============================================================

def mixup_images(img1: np.ndarray, boxes1: list,
                 img2: np.ndarray, boxes2: list,
                 alpha: float = 0.4) -> Tuple[np.ndarray, list]:
    """
    Standard Mixup: blend pixel values, merge all boxes
    λ ~ Beta(alpha, alpha)
    """
    lam = np.random.beta(alpha, alpha)
    lam = max(lam, 1 - lam)   # đảm bảo ảnh chính luôn dominant

    # Resize img2 về cùng size img1
    h, w = img1.shape[:2]
    img2_resized = cv2.resize(img2, (w, h))

    # Blend ảnh
    mixed = cv2.addWeighted(img1, lam, img2_resized, 1 - lam, 0)

    # Merge tất cả boxes — không filter vì cả 2 nodule đều thật
    merged_boxes = boxes1 + boxes2

    return mixed, merged_boxes


def cutmix_images(img1: np.ndarray, boxes1: list,
                  img2: np.ndarray, boxes2: list,
                  alpha: float = 0.5) -> Tuple[np.ndarray, list]:
    """
    CutMix: dán một vùng hình chữ nhật từ img2 vào img1
    Phù hợp hơn cho detection vì nodule không bị blur
    """
    h, w = img1.shape[:2]
    img2_resized = cv2.resize(img2, (w, h))

    lam = np.random.beta(alpha, alpha)

    # Random box kích thước theo lambda
    cut_ratio = np.sqrt(1 - lam)
    cut_h = int(h * cut_ratio)
    cut_w = int(w * cut_ratio)

    # Random center
    cx = np.random.randint(w)
    cy = np.random.randint(h)

    x1 = max(0, cx - cut_w // 2)
    y1 = max(0, cy - cut_h // 2)
    x2 = min(w, cx + cut_w // 2)
    y2 = min(h, cy + cut_h // 2)

    # Paste vùng từ img2
    result = img1.copy()
    result[y1:y2, x1:x2] = img2_resized[y1:y2, x1:x2]

    # Lọc boxes từ img2 — chỉ giữ box nằm trong vùng paste
    paste_boxes = []
    for box in boxes2:
        _, bcx, bcy, bw, bh = box
        bx1, by1 = (bcx - bw/2), (bcy - bh/2)
        bx2, by2 = (bcx + bw/2), (bcy + bh/2)

        # Normalize coords của patch
        px1, py1 = x1/w, y1/h
        px2, py2 = x2/w, y2/h

        # Kiểm tra overlap với paste region
        inter_x1 = max(bx1, px1)
        inter_y1 = max(by1, py1)
        inter_x2 = min(bx2, px2)
        inter_y2 = min(by2, py2)

        if inter_x2 > inter_x1 and inter_y2 > inter_y1:
            inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
            box_area   = bw * bh
            if box_area > 0 and inter_area / box_area > 0.4:
                paste_boxes.append(box)

    # Lọc boxes từ img1 — bỏ box bị paste đè lên
    kept_boxes1 = []
    for box in boxes1:
        _, bcx, bcy, bw, bh = box
        bx1_, by1_ = (bcx - bw/2), (bcy - bh/2)
        bx2_, by2_ = (bcx + bw/2), (bcy + bh/2)

        px1n, py1n = x1/w, y1/h
        px2n, py2n = x2/w, y2/h

        # Tính overlap
        ox1 = max(bx1_, px1n)
        oy1 = max(by1_, py1n)
        ox2 = min(bx2_, px2n)
        oy2 = min(by2_, py2n)

        if ox2 > ox1 and oy2 > oy1:
            overlap = (ox2 - ox1) * (oy2 - oy1) / (bw * bh + 1e-6)
            if overlap < 0.5:   # giữ lại nếu bị đè < 50%
                kept_boxes1.append(box)
        else:
            kept_boxes1.append(box)

    return result, kept_boxes1 + paste_boxes


def nodule_copy_paste(img1: np.ndarray, boxes1: list,
                      img2: np.ndarray, boxes2: list,
                      max_paste: int = 2) -> Tuple[np.ndarray, list]:
    """
    Copy-Paste: cắt nodule từ img2, paste vào vị trí random trên img1
    Đặc biệt hiệu quả khi nodule nhỏ và rare
    """
    if not boxes2:
        return img1, boxes1

    h, w = img1.shape[:2]
    img2_resized = cv2.resize(img2, (w, h))
    result = img1.copy()
    new_boxes = list(boxes1)

    # Chọn ngẫu nhiên tối đa max_paste nodule để paste
    selected = random.sample(boxes2, min(max_paste, len(boxes2)))

    for box in selected:
        _, bcx, bcy, bw, bh = box

        # Crop nodule patch từ img2
        px1 = int((bcx - bw/2) * w)
        py1 = int((bcy - bh/2) * h)
        px2 = int((bcx + bw/2) * w)
        py2 = int((bcy + bh/2) * h)

        px1, py1 = max(0, px1), max(0, py1)
        px2, py2 = min(w, px2), min(h, py2)

        if px2 <= px1 or py2 <= py1:
            continue

        nodule_patch = img2_resized[py1:py2, px1:px2]
        patch_h, patch_w = nodule_patch.shape[:2]

        # Random position mới trên img1 (tránh edges)
        margin = 0.1
        new_cx = random.uniform(margin + bw/2, 1 - margin - bw/2)
        new_cy = random.uniform(margin + bh/2, 1 - margin - bh/2)

        nx1 = int((new_cx - bw/2) * w)
        ny1 = int((new_cy - bh/2) * h)
        nx2 = nx1 + patch_w
        ny2 = ny1 + patch_h

        # Clip
        nx2 = min(nx2, w)
        ny2 = min(ny2, h)
        actual_pw = nx2 - nx1
        actual_ph = ny2 - ny1

        if actual_pw <= 0 or actual_ph <= 0:
            continue

        # Paste với Poisson blending để trông tự nhiên hơn
        try:
            mask = 255 * np.ones(nodule_patch[:actual_ph, :actual_pw].shape[:2],
                                  nodule_patch.dtype)
            center = (nx1 + actual_pw//2, ny1 + actual_ph//2)
            result = cv2.seamlessClone(
                nodule_patch[:actual_ph, :actual_pw],
                result, mask, center, cv2.NORMAL_CLONE
            )
        except Exception:
            # Fallback: simple paste
            result[ny1:ny2, nx1:nx2] = nodule_patch[:actual_ph, :actual_pw]

        new_boxes.append([0, new_cx, new_cy, bw, bh])

    return result, new_boxes