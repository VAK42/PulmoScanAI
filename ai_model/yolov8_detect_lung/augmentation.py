import cv2
import numpy as np
import albumentations as A
import random


class LungWindowJitter(A.ImageOnlyTransform):
    def __init__(self, brightness_range=0.15, contrast_range=0.15,
                 always_apply=False, p=0.5):
        super().__init__(always_apply, p)
        self.brightness_range = brightness_range
        self.contrast_range   = contrast_range

    def apply(self, img, brightness_delta=0, contrast_factor=1.0, **params):
        img  = img.astype(np.float32)
        mean = img.mean()
        img  = (img - mean) * contrast_factor + mean + brightness_delta
        return np.clip(img, 0, 255).astype(np.uint8)

    def get_params(self):
        return {
            "brightness_delta": random.uniform(
                -self.brightness_range * 255,
                 self.brightness_range * 255),
            "contrast_factor": random.uniform(
                1 - self.contrast_range,
                1 + self.contrast_range),
        }

    def get_transform_init_args_names(self):
        return ("brightness_range", "contrast_range")


class GaussianNoiseCT(A.ImageOnlyTransform):
    def __init__(self, noise_range=(5, 25), always_apply=False, p=0.5):
        super().__init__(always_apply, p)
        self.noise_range = noise_range

    def apply(self, img, noise_std=10, **params):
        noise = np.random.normal(0, noise_std, img.shape).astype(np.float32)
        return np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)

    def get_params(self):
        return {"noise_std": random.uniform(*self.noise_range)}

    def get_transform_init_args_names(self):
        return ("noise_range",)


def get_train_transforms(img_size: int = 512) -> A.Compose:
    return A.Compose([

        A.HorizontalFlip(p=0.5),
        A.VerticalFlip(p=0.3),

        # API mới: dùng Affine thay ShiftScaleRotate
        A.Affine(
            rotate=(-20, 20),
            translate_percent={"x": (-0.05, 0.05), "y": (-0.05, 0.05)},
            scale=(0.85, 1.15),
            border_mode=cv2.BORDER_CONSTANT,
            cval=0,
            p=0.5
        ),

        # ElasticTransform API mới
        A.ElasticTransform(
            alpha=30,
            sigma=5,
            border_mode=cv2.BORDER_CONSTANT,
            value=0,
            p=0.2
        ),

        LungWindowJitter(brightness_range=0.12, contrast_range=0.12, p=0.6),
        GaussianNoiseCT(noise_range=(3, 20), p=0.5),

        A.OneOf([
            A.GaussianBlur(blur_limit=(3, 5), p=1.0),
            A.MedianBlur(blur_limit=3, p=1.0),
        ], p=0.3),

        A.CLAHE(clip_limit=(1.0, 3.0), tile_grid_size=(8, 8), p=0.4),

        # CoarseDropout API mới
        A.CoarseDropout(
            num_holes_range=(1, 6),
            hole_height_range=(8, 24),
            hole_width_range=(8, 24),
            fill=0,
            p=0.2
        ),

        A.Resize(img_size, img_size),

    ], bbox_params=A.BboxParams(
        format="yolo",
        min_visibility=0.3,
        label_fields=["class_labels"],
    ))


def get_val_transforms(img_size: int = 512) -> A.Compose:
    return A.Compose([
        A.Resize(img_size, img_size),
    ], bbox_params=A.BboxParams(
        format="yolo",
        min_visibility=0.3,
        label_fields=["class_labels"],
    ))
