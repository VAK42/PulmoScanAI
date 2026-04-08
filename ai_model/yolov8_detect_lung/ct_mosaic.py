# ct_mosaic.py
import cv2
import numpy as np
import random
import json
from pathlib import Path
from typing import List, Tuple, Dict, Optional


# ============================================================
# HELPERS
# ============================================================

def load_image(path: str, img_size: int = 512) -> np.ndarray:
    img = cv2.imread(path)
    if img is None:
        return np.zeros((img_size, img_size, 3), dtype=np.uint8)
    return cv2.resize(img, (img_size, img_size))


def load_boxes(lbl_path: str) -> List[List[float]]:
    """Trả về list [class, cx, cy, w, h]"""
    p = Path(lbl_path)
    if not p.exists():
        return []
    lines = p.read_text().strip().split("\n")
    boxes = []
    for line in lines:
        if line.strip():
            parts = list(map(float, line.split()))
            if len(parts) == 5:
                boxes.append(parts)
    return boxes


def clip_box(cx, cy, w, h, margin=0.005):
    """Clip box về [0, 1], bỏ nếu quá nhỏ"""
    x1 = max(0.0, cx - w / 2)
    y1 = max(0.0, cy - h / 2)
    x2 = min(1.0, cx + w / 2)
    y2 = min(1.0, cy + h / 2)

    new_w = x2 - x1
    new_h = y2 - y1

    if new_w < margin or new_h < margin:
        return None

    return [(x1 + x2) / 2, (y1 + y2) / 2, new_w, new_h]


# ============================================================
# STRATEGY 1: CONSECUTIVE SLICES MOSAIC
# Ghép 4 slice liên tiếp từ cùng 1 bệnh nhân
# ============================================================

def consecutive_mosaic(
    series_slices: List[dict],
    anchor_idx: int,          # index trong series_slices (không phải slice_idx)
    img_size: int = 512,
    cut_range: Tuple[float, float] = (0.35, 0.65),
) -> Tuple[np.ndarray, List[List[float]]]:
    """
    Lấy 4 slice liên tiếp: anchor-1, anchor, anchor+1, anchor+2
    Ghép theo layout:
        [anchor-1 | anchor  ]
        [anchor+1 | anchor+2]
    
    Slice trung tâm (anchor) luôn ở vị trí top-right
    vì thường chứa nodule rõ nhất.
    """
    n = len(series_slices)

    # Chọn 4 slice xung quanh anchor
    indices = [
        max(0, anchor_idx - 1),
        anchor_idx,
        min(n - 1, anchor_idx + 1),
        min(n - 1, anchor_idx + 2),
    ]

    slices_data = [series_slices[i] for i in indices]

    # Random cut point
    cut_x = int(img_size * random.uniform(*cut_range))
    cut_y = int(img_size * random.uniform(*cut_range))

    # Canvas
    canvas = np.zeros((img_size, img_size, 3), dtype=np.uint8)

    # Regions: [top-left, top-right, bottom-left, bottom-right]
    regions = [
        (0,     0,     cut_x,    cut_y),     # top-left
        (cut_x, 0,     img_size, cut_y),     # top-right
        (0,     cut_y, cut_x,    img_size),  # bottom-left
        (cut_x, cut_y, img_size, img_size),  # bottom-right
    ]

    all_boxes = []

    for tile_idx, (sd, region) in enumerate(zip(slices_data, regions)):
        rx1, ry1, rx2, ry2 = region
        rw = rx2 - rx1
        rh = ry2 - ry1

        # Load và crop tile
        img = load_image(sd["img"], img_size)

        # Crop phần tile từ ảnh gốc tương ứng với region
        # (crop từ center để giữ nội dung phổi)
        if tile_idx == 0:    # top-left: lấy phần bottom-right của ảnh
            crop = img[img_size - rh:, img_size - rw:]
        elif tile_idx == 1:  # top-right: lấy phần bottom-left
            crop = img[img_size - rh:, :rw]
        elif tile_idx == 2:  # bottom-left: lấy phần top-right
            crop = img[:rh, img_size - rw:]
        else:                # bottom-right: lấy phần top-left
            crop = img[:rh, :rw]

        # Paste vào canvas
        canvas[ry1:ry2, rx1:rx2] = crop

        # Transform boxes
        boxes = load_boxes(sd["lbl"])
        for box in boxes:
            cls, cx, cy, bw, bh = box

            # Convert cx/cy về pixel trong ảnh gốc
            px = cx * img_size
            py = cy * img_size

            # Tính offset tương ứng với cách crop
            if tile_idx == 0:
                px_in_crop = px - (img_size - rw)
                py_in_crop = py - (img_size - rh)
            elif tile_idx == 1:
                px_in_crop = px
                py_in_crop = py - (img_size - rh)
            elif tile_idx == 2:
                px_in_crop = px - (img_size - rw)
                py_in_crop = py
            else:
                px_in_crop = px
                py_in_crop = py

            # Bỏ nếu nằm ngoài crop region
            if not (0 <= px_in_crop < rw and 0 <= py_in_crop < rh):
                continue

            # Convert về canvas coordinates (normalized)
            canvas_cx = (rx1 + px_in_crop) / img_size
            canvas_cy = (ry1 + py_in_crop) / img_size
            canvas_bw = bw * rw / img_size
            canvas_bh = bh * rh / img_size

            clipped = clip_box(canvas_cx, canvas_cy, canvas_bw, canvas_bh)
            if clipped:
                all_boxes.append([cls] + clipped)

    return canvas, all_boxes


# ============================================================
# STRATEGY 2: MULTI-PATIENT MOSAIC
# Ghép 4 slice từ 4 bệnh nhân khác nhau
# Tốt cho học context phân biệt patients
# ============================================================

def multi_patient_mosaic(
    all_series: Dict[str, List[dict]],
    anchor_series_uid: str,
    anchor_slice_idx: int,
    img_size: int = 512,
    cut_range: Tuple[float, float] = (0.4, 0.6),
    prefer_nodule: bool = True,
) -> Tuple[np.ndarray, List[List[float]]]:
    """
    Tile 0 (top-left): anchor slice (target patient)
    Tile 1-3: random slice từ 3 patients khác nhau
    
    prefer_nodule=True → ưu tiên chọn slice có nodule từ các patient khác
    """
    cut_x = int(img_size * random.uniform(*cut_range))
    cut_y = int(img_size * random.uniform(*cut_range))

    regions = [
        (0,     0,     cut_x,    cut_y),
        (cut_x, 0,     img_size, cut_y),
        (0,     cut_y, cut_x,    img_size),
        (cut_x, cut_y, img_size, img_size),
    ]

    # Chọn 3 series khác
    other_uids = [u for u in all_series.keys() if u != anchor_series_uid]
    selected_uids = random.sample(other_uids, min(3, len(other_uids)))

    # Xây dựng 4 tiles
    anchor_slices = all_series[anchor_series_uid]
    real_anchor = min(anchor_slice_idx, len(anchor_slices) - 1)

    tiles = [anchor_slices[real_anchor]]

    for uid in selected_uids:
        s_list = all_series[uid]
        if prefer_nodule:
            nodule_slices = [s for s in s_list if s["has_nodule"]]
            pool = nodule_slices if nodule_slices else s_list
        else:
            pool = s_list
        tiles.append(random.choice(pool))

    # Pad nếu thiếu (edge case: ít hơn 4 patients)
    while len(tiles) < 4:
        tiles.append(tiles[-1])

    canvas    = np.zeros((img_size, img_size, 3), dtype=np.uint8)
    all_boxes = []

    for tile, region in zip(tiles, regions):
        rx1, ry1, rx2, ry2 = region
        rw, rh = rx2 - rx1, ry2 - ry1

        img   = load_image(tile["img"], img_size)
        boxes = load_boxes(tile["lbl"])

        # Resize tile về đúng kích thước region
        tile_img = cv2.resize(img, (rw, rh))
        canvas[ry1:ry2, rx1:rx2] = tile_img

        scale_x = rw / img_size
        scale_y = rh / img_size

        for box in boxes:
            cls, cx, cy, bw, bh = box

            canvas_cx = (rx1 + cx * rw) / img_size
            canvas_cy = (ry1 + cy * rh) / img_size
            canvas_bw = bw * scale_x
            canvas_bh = bh * scale_y

            clipped = clip_box(canvas_cx, canvas_cy, canvas_bw, canvas_bh)
            if clipped:
                all_boxes.append([cls] + clipped)

    return canvas, all_boxes


# ============================================================
# STRATEGY 3: SCALE JITTER MOSAIC
# Mỗi tile được zoom ở mức khác nhau → học multi-scale
# ============================================================

def scale_jitter_mosaic(
    series_slices: List[dict],
    anchor_idx: int,
    img_size: int = 512,
    scale_range: Tuple[float, float] = (0.5, 1.5),
) -> Tuple[np.ndarray, List[List[float]]]:
    """
    4 slice liên tiếp, mỗi tile random zoom khác nhau.
    Giúp model học nodule ở nhiều kích thước.
    """
    n = len(series_slices)
    indices = [
        max(0, anchor_idx - 1),
        anchor_idx,
        min(n - 1, anchor_idx + 1),
        min(n - 1, anchor_idx + 2),
    ]

    cut_x = img_size // 2
    cut_y = img_size // 2

    regions = [
        (0,     0,     cut_x,    cut_y),
        (cut_x, 0,     img_size, cut_y),
        (0,     cut_y, cut_x,    img_size),
        (cut_x, cut_y, img_size, img_size),
    ]

    canvas    = np.zeros((img_size, img_size, 3), dtype=np.uint8)
    all_boxes = []

    for i, (s_idx, region) in enumerate(zip(indices, regions)):
        sd = series_slices[s_idx]
        rx1, ry1, rx2, ry2 = region
        rw, rh = rx2 - rx1, ry2 - ry1

        img   = load_image(sd["img"], img_size)
        boxes = load_boxes(sd["lbl"])

        # Random scale cho tile này
        scale = random.uniform(*scale_range)
        new_w = int(img_size * scale)
        new_h = int(img_size * scale)

        # Scale ảnh
        img_scaled = cv2.resize(img, (new_w, new_h))

        # Random crop về kích thước tile
        if new_w > rw:
            ox = random.randint(0, new_w - rw)
        else:
            ox = 0
        if new_h > rh:
            oy = random.randint(0, new_h - rh)
        else:
            oy = 0

        crop = img_scaled[oy:oy + rh, ox:ox + rw]

        # Pad nếu crop nhỏ hơn region
        pad_h = rh - crop.shape[0]
        pad_w = rw - crop.shape[1]
        if pad_h > 0 or pad_w > 0:
            crop = np.pad(crop, ((0, pad_h), (0, pad_w), (0, 0)))

        canvas[ry1:ry2, rx1:rx2] = crop[:rh, :rw]

        # Transform boxes theo scale + crop
        for box in boxes:
            cls, cx, cy, bw, bh = box

            # Pixel trong ảnh scaled
            px = cx * new_w
            py = cy * new_h
            pw = bw * new_w
            ph = bh * new_h

            # Sau crop offset
            px_crop = px - ox
            py_crop = py - oy

            # Kiểm tra nằm trong crop region
            if not (0 <= px_crop < rw and 0 <= py_crop < rh):
                continue

            # Canvas normalized
            canvas_cx = (rx1 + px_crop) / img_size
            canvas_cy = (ry1 + py_crop) / img_size
            canvas_bw = pw / img_size
            canvas_bh = ph / img_size

            clipped = clip_box(canvas_cx, canvas_cy, canvas_bw, canvas_bh)
            if clipped:
                all_boxes.append([cls] + clipped)

    return canvas, all_boxes