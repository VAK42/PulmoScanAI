# train_custom_aug.py
from ultralytics import YOLO

model = YOLO("yolov8m.pt")

model.train(
    data   = "luna16.yaml",
    epochs = 100,
    imgsz  = 512,
    batch  = 16,
    device = 0,

    # ── TẮT toàn bộ built-in augmentation ──
    mosaic    = 0.0,
    mixup     = 0.0,
    copy_paste= 0.0,
    degrees   = 0.0,
    translate = 0.0,
    scale     = 0.0,
    shear     = 0.0,
    perspective = 0.0,
    flipud    = 0.0,
    fliplr    = 0.0,
    hsv_h     = 0.0,
    hsv_s     = 0.0,
    hsv_v     = 0.0,

    # ── Dùng custom dataset đã augment ──
    # (pre-augmented offline) hoặc custom trainer
    
    # Optimizer
    optimizer     = "AdamW",
    lr0           = 0.001,
    lrf           = 0.005,
    warmup_epochs = 5,
    cos_lr        = True,
    weight_decay  = 0.0005,

    # Detection params
    conf = 0.25,
    iou  = 0.45,

    project = "runs/luna16",
    name    = "yolov8m_custom_aug",
)