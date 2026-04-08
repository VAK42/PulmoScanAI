from ultralytics import YOLO

model = YOLO("runs/detect/runs/luna16/yolov8m_nodule2/weights/best.pt")

model.train(
    data   = "luna16.yaml",
    epochs = 50,
    imgsz  = 512,
    batch  = 16,
    device = 0,

    # ── Key changes để tăng Recall ──

    # 1. Giảm conf threshold → detect nhiều hơn, bỏ sót ít hơn
    conf = 0.15,

    # 2. Tăng weight cho box loss → model học bbox chính xác hơn
    box  = 9.0,   # default 7.5

    # 3. Tăng weight cho object loss → model tự tin hơn khi có object
    cls  = 0.3,   # default 0.5, giảm để ưu tiên recall

    # 4. Augmentation mạnh hơn cho nodule nhỏ
    scale    = 0.5,   # zoom in nhiều hơn
    fliplr   = 0.5,
    flipud   = 0.5,
    mosaic   = 0.0,   # vẫn tắt
    mixup    = 0.0,

    # 5. LR nhỏ hơn vì đang fine-tune
    lr0      = 0.0001,
    lrf      = 0.01,
    cos_lr   = True,

    warmup_epochs = 3,
    optimizer     = "AdamW",
    weight_decay  = 0.0005,

    # 6. Patience cao hơn
    patience = 30,

    project = "runs/luna16",
    name    = "yolov8m_highrecall",
    save    = True,
    plots   = True,
)
