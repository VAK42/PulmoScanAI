# train.py
from ultralytics import YOLO

model = YOLO("yolov8m.pt")   # medium: cân bằng speed/accuracy
                               # hoặc yolov8l.pt nếu GPU đủ mạnh

results = model.train(
    data    = "luna16.yaml",
    epochs  = 100,
    imgsz   = 512,
    batch   = 16,              # giảm xuống 8 nếu OOM
    workers = 4,
    device  = 0,               # GPU 0

    # Augmentation — quan trọng với medical image
    flipud  = 0.5,             # flip dọc
    fliplr  = 0.5,             # flip ngang
    degrees = 15,              # rotation nhỏ
    scale   = 0.3,
    mosaic  = 0.0,             # TẮT mosaic — không phù hợp CT
    mixup   = 0.0,             # TẮT mixup

    # Optimizer
    optimizer = "AdamW",
    lr0       = 0.001,
    lrf       = 0.01,
    warmup_epochs = 5,
    cos_lr    = True,

    # Threshold — nodule nhỏ cần conf thấp hơn
    conf    = 0.25,
    iou     = 0.5,

    # Save
    project = "runs/luna16",
    name    = "yolov8m_nodule",
    save    = True,
)