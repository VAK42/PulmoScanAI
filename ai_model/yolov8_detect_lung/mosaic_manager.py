# mosaic_manager.py
import json
import random
import numpy as np
from typing import Tuple, List, Optional
from ct_mosaic import (
    consecutive_mosaic,
    multi_patient_mosaic,
    scale_jitter_mosaic,
)


class CTMosaicManager:
    """
    Quản lý và phối hợp 3 chiến lược mosaic.
    
    Xác suất mặc định:
        consecutive  40% — anatomy liên tục, stable nhất
        multi_patient 35% — học phân biệt giữa patients  
        scale_jitter  25% — học multi-scale
    """

    def __init__(
        self,
        patient_index_json: str,
        img_size: int = 512,
        p_consecutive:   float = 0.40,
        p_multi_patient: float = 0.35,
        p_scale_jitter:  float = 0.25,
    ):
        with open(patient_index_json) as f:
            self.all_series = json.load(f)

        self.series_uids = list(self.all_series.keys())
        self.img_size    = img_size

        # Normalize xác suất
        total = p_consecutive + p_multi_patient + p_scale_jitter
        self.p_consecutive   = p_consecutive   / total
        self.p_multi_patient = p_multi_patient / total
        self.p_scale_jitter  = p_scale_jitter  / total

        # Build flat list of (series_uid, local_idx) cho nodule slices
        self.nodule_samples = []
        self.all_samples    = []

        for uid, slices in self.all_series.items():
            for local_idx, s in enumerate(slices):
                self.all_samples.append((uid, local_idx))
                if s["has_nodule"]:
                    self.nodule_samples.append((uid, local_idx))

        print(f"CTMosaicManager ready:")
        print(f"  Series:         {len(self.series_uids)}")
        print(f"  All samples:    {len(self.all_samples)}")
        print(f"  Nodule samples: {len(self.nodule_samples)}")

    def sample_anchor(self, prefer_nodule: bool = True
                      ) -> Tuple[str, int]:
        """Chọn anchor slice ngẫu nhiên"""
        pool = self.nodule_samples if (
            prefer_nodule and self.nodule_samples
        ) else self.all_samples
        return random.choice(pool)

    def get_mosaic(
        self,
        strategy: Optional[str] = None,
        prefer_nodule_anchor: bool = True,
    ) -> Tuple[np.ndarray, List[List[float]]]:
        """
        Tạo 1 mosaic.
        strategy: None (random), 'consecutive', 'multi_patient', 'scale_jitter'
        """
        # Chọn strategy
        if strategy is None:
            r = random.random()
            if r < self.p_consecutive:
                strategy = "consecutive"
            elif r < self.p_consecutive + self.p_multi_patient:
                strategy = "multi_patient"
            else:
                strategy = "scale_jitter"

        # Chọn anchor
        uid, local_idx = self.sample_anchor(prefer_nodule_anchor)
        series_slices  = self.all_series[uid]

        if strategy == "consecutive":
            return consecutive_mosaic(
                series_slices, local_idx, self.img_size
            )

        elif strategy == "multi_patient":
            return multi_patient_mosaic(
                self.all_series, uid, local_idx, self.img_size
            )

        elif strategy == "scale_jitter":
            return scale_jitter_mosaic(
                series_slices, local_idx, self.img_size
            )

        else:
            raise ValueError(f"Unknown strategy: {strategy}")

    def generate_batch(
        self,
        n: int,
        output_images_dir: str,
        output_labels_dir: str,
        prefix: str = "mosaic",
    ):
        """Tạo N ảnh mosaic và lưu ra disk (offline augmentation)"""
        import cv2
        from pathlib import Path

        out_img = Path(output_images_dir)
        out_lbl = Path(output_labels_dir)
        out_img.mkdir(parents=True, exist_ok=True)
        out_lbl.mkdir(parents=True, exist_ok=True)

        from tqdm import tqdm
        stats = {"consecutive": 0, "multi_patient": 0, "scale_jitter": 0}

        for i in tqdm(range(n), desc="Generating CT Mosaics"):
            r = random.random()
            if r < self.p_consecutive:
                strategy = "consecutive"
            elif r < self.p_consecutive + self.p_multi_patient:
                strategy = "multi_patient"
            else:
                strategy = "scale_jitter"

            canvas, boxes = self.get_mosaic(strategy=strategy)
            stats[strategy] += 1

            # Lưu ảnh
            fname = f"{prefix}_{strategy}_{i:05d}"
            cv2.imwrite(str(out_img / f"{fname}.jpg"), canvas)

            # Lưu label
            with open(out_lbl / f"{fname}.txt", "w") as f:
                for box in boxes:
                    cls = int(box[0])
                    coords = " ".join(f"{v:.6f}" for v in box[1:])
                    f.write(f"{cls} {coords}\n")

        print("\nGeneration stats:")
        for k, v in stats.items():
            print(f"  {k:15s}: {v:5d} ({v/n*100:.1f}%)")