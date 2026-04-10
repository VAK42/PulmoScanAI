import cv2
import numpy as np
import random


def clahe(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8,8)
    )

    gray = clahe.apply(gray)

    return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


def gaussian_noise(img):

    noise = np.random.normal(0, 5, img.shape)

    img = img + noise
    img = np.clip(img, 0, 255)

    return img.astype("uint8")


def random_brightness(img):

    alpha = random.uniform(0.9, 1.1)
    beta = random.uniform(-10, 10)

    return cv2.convertScaleAbs(img, alpha=alpha, beta=beta)


def augment_xray(img):

    if random.random() < 0.5:
        img = clahe(img)

    if random.random() < 0.3:
        img = gaussian_noise(img)

    if random.random() < 0.3:
        img = random_brightness(img)

    return img