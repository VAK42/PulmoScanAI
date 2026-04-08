# dataset.py
import torch
from torch.utils.data import Dataset
import cv2
import numpy as np
import random
from pathlib import Path
from augmentation import get_train_transforms, get_val_transforms
from mixup import mixup_images, cutmix_images, nodule_copy_paste


class LUNADataset(Dataset):
    def __init__(self,
                 images_dir: str,
                 labels_dir: str,
                 img_size: int = 512,
                 mode: str = "train",
                 mixup_prob: float = 0.3,
                 cutmix_prob: float = 0.2,
                 copypaste_prob: float = 0.3):

        self.images_dir    = Path(images_dir)
        self.labels_dir    = Path(labels_dir)
        self.img_size      = img_size
        self.mode          = mode
        self.mixup_prob    = mixup_prob
        self.cutmix_prob   = cutmix_prob
        self.copypaste_prob = copypaste_prob

        # Collect all image paths
        self.samples = sorted(self.images_dir.glob("*.jpg"))
        print(f"[{mode}] {len(self.samples)} samples loaded")

        self.transform = (get_train_transforms(img_size) if mode == "train"
                          else get_val_transforms(img_size))

    def __len__(self):
        return len(self.samples)

    def _load(self, idx: int):
        img_path = self.samples[idx]
        lbl_path = self.labels_dir / (img_path.stem + ".txt")

        img = cv2.imread(str(img_path))
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        boxes, labels = [], []
        if lbl_path.exists():
            content = lbl_path.read_text().strip()
            if content:
                for line in content.split("\n"):
                    parts = list(map(float, line.split()))
                    if len(parts) == 5:
                        labels.append(int(parts[0]))
                        boxes.append(parts[1:])    # cx cy w h

        return img, boxes, labels

    def _apply_mixup_strategy(self, img, boxes, labels):
        """Áp dụng 1 trong các chiến lược mixup"""
        rand_idx = random.randint(0, len(self.samples) - 1)
        img2, boxes2, _ = self._load(rand_idx)
        img2 = cv2.cvtColor(img2, cv2.COLOR_BGR2RGB) if len(img2.shape) == 3 else img2

        boxes1_full = [[0] + b for b in boxes]
        boxes2_full = [[0] + b for b in boxes2]

        r = random.random()

        if r < self.mixup_prob:
            img, merged = mixup_images(img, boxes1_full, img2, boxes2_full)
        elif r < self.mixup_prob + self.cutmix_prob:
            img, merged = cutmix_images(img, boxes1_full, img2, boxes2_full)
        elif r < self.mixup_prob + self.cutmix_prob + self.copypaste_prob:
            img, merged = nodule_copy_paste(img, boxes1_full, img2, boxes2_full)
        else:
            return img, boxes, labels

        new_boxes  = [b[1:] for b in merged]
        new_labels = [int(b[0]) for b in merged]
        return img, new_boxes, new_labels

    def __getitem__(self, idx: int):
        img, boxes, labels = self._load(idx)

        # Áp dụng mixup/cutmix/copypaste (chỉ khi training)
        if self.mode == "train" and (self.mixup_prob + self.cutmix_prob + 
                                      self.copypaste_prob) > 0:
            img, boxes, labels = self._apply_mixup_strategy(img, boxes, labels)

        # Albumentations transform
        if boxes:
            transformed = self.transform(
                image=img,
                bboxes=boxes,
                class_labels=labels
            )
        else:
            transformed = self.transform(image=img, bboxes=[], class_labels=[])

        img_t  = transformed["image"]
        boxes_t = transformed["bboxes"]
        labels_t = transformed["class_labels"]

        return img_t, boxes_t, labels_t