# dataset_with_mosaic.py
import torch
from torch.utils.data import Dataset
import cv2
import numpy as np
import random
from pathlib import Path

from augmentation import get_train_transforms, get_val_transforms
from mixup import mixup_images, cutmix_images, nodule_copy_paste
from mosaic_manager import CTMosaicManager


class LUNADatasetV2(Dataset):
    def __init__(
        self,
        images_dir:          str,
        labels_dir:          str,
        patient_index_json:  str,
        img_size:            int   = 512,
        mode:                str   = "train",
        # Xác suất áp dụng từng strategy
        p_mosaic:            float = 0.40,
        p_mixup:             float = 0.20,
        p_cutmix:            float = 0.15,
        p_copypaste:         float = 0.25,
        # p_none = 1 - tổng các p trên
    ):
        self.images_dir = Path(images_dir)
        self.labels_dir = Path(labels_dir)
        self.img_size   = img_size
        self.mode       = mode

        self.samples = sorted(self.images_dir.glob("*.jpg"))
        print(f"[{mode}] {len(self.samples)} base samples")

        self.transform = (get_train_transforms(img_size) if mode == "train"
                          else get_val_transforms(img_size))

        if mode == "train":
            self.mosaic_manager = CTMosaicManager(
                patient_index_json,
                img_size = img_size,
            )

        # Normalize probabilities
        total_p = p_mosaic + p_mixup + p_cutmix + p_copypaste
        assert total_p <= 1.0, "Tổng xác suất không được vượt quá 1.0"

        self.p_mosaic    = p_mosaic
        self.p_mixup     = p_mixup
        self.p_cutmix    = p_cutmix
        self.p_copypaste = p_copypaste
        # p_none = 1 - total_p (dùng ảnh gốc)

    # ----------------------------------------------------------
    def _load(self, idx: int):
        img_path = self.samples[idx]
        lbl_path = self.labels_dir / (img_path.stem + ".txt")

        img = cv2.imread(str(img_path))
        if img is None:
            img = np.zeros((self.img_size, self.img_size, 3), np.uint8)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        boxes, labels = [], []
        if lbl_path.exists():
            for line in lbl_path.read_text().strip().split("\n"):
                if line.strip():
                    p = list(map(float, line.split()))
                    if len(p) == 5:
                        labels.append(int(p[0]))
                        boxes.append(p[1:])

        return img, boxes, labels

    # ----------------------------------------------------------
    def _load_random(self):
        return self._load(random.randint(0, len(self.samples) - 1))

    # ----------------------------------------------------------
    def _apply_strategy(self, img, boxes, labels):
        r = random.random()

        # Mosaic
        if r < self.p_mosaic:
            canvas, raw_boxes = self.mosaic_manager.get_mosaic()
            new_boxes  = [b[1:] for b in raw_boxes]
            new_labels = [int(b[0]) for b in raw_boxes]
            return canvas, new_boxes, new_labels

        r -= self.p_mosaic

        # Mixup
        if r < self.p_mixup:
            img2, boxes2, _ = self._load_random()
            b1 = [[0] + b for b in boxes]
            b2 = [[0] + b for b in boxes2]
            out_img, merged = mixup_images(img, b1, img2, b2)
            return out_img, [b[1:] for b in merged], [int(b[0]) for b in merged]

        r -= self.p_mixup

        # CutMix
        if r < self.p_cutmix:
            img2, boxes2, _ = self._load_random()
            b1 = [[0] + b for b in boxes]
            b2 = [[0] + b for b in boxes2]
            out_img, merged = cutmix_images(img, b1, img2, b2)
            return out_img, [b[1:] for b in merged], [int(b[0]) for b in merged]

        r -= self.p_cutmix

        # Copy-Paste
        if r < self.p_copypaste:
            img2, boxes2, _ = self._load_random()
            b1 = [[0] + b for b in boxes]
            b2 = [[0] + b for b in boxes2]
            out_img, merged = nodule_copy_paste(img, b1, img2, b2)
            return out_img, [b[1:] for b in merged], [int(b[0]) for b in merged]

        # No augmentation
        return img, boxes, labels

    # ----------------------------------------------------------
    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx: int):
        img, boxes, labels = self._load(idx)

        if self.mode == "train":
            img, boxes, labels = self._apply_strategy(img, boxes, labels)

        # Albumentations
        transformed = self.transform(
            image        = img,
            bboxes       = boxes if boxes else [],
            class_labels = labels if labels else [],
        )

        return (
            transformed["image"],
            transformed["bboxes"],
            transformed["class_labels"],
        )