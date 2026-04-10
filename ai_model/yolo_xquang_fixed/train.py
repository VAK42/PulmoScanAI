from ultralytics import YOLO

model = YOLO("yolov8s.pt")  # small model for small dataset

model.train(
    data="dataset/data.yaml",
    epochs=200,
    imgsz=1024,          # larger input to preserve small nodules
    batch=2,
    patience=30,
    augment=True,
    mosaic=1.0,
    mixup=0.3,
    fliplr=0.5,
    flipud=0.5,
    degrees=15,
    scale=0.5,
    translate=0.2,
    hsv_h=0.0,           # X-ray grayscale, no hue aug
    hsv_s=0.0,
    hsv_v=0.3,
    name="jsrt_nodule",
    project="runs",
)
