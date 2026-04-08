# compare_models.py
from ultralytics import YOLO

original  = YOLO("runs/detect/runs/luna16/yolov8m_nodule2/weights/best.pt")
finetuned = YOLO("runs/detect/runs/luna16/yolov8m_highrecall/weights/best.pt")

for name, m in [("Original", original), ("Fine-tuned", finetuned)]:
    r = m.val(data="luna16.yaml", conf=0.15, iou=0.5, verbose=False)
    print(f"\n{name}:")
    print(f"  Precision: {r.box.mp:.3f}")
    print(f"  Recall:    {r.box.mr:.3f}")
    print(f"  mAP50:     {r.box.map50:.3f}")