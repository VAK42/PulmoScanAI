import json
import re
from pathlib import Path
from collections import defaultdict

IMAGES_DIR  = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset/images/train"
LABELS_DIR  = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/yolo_dataset/labels/train"
OUTPUT_JSON = "/media/truong/01DBB45ECE0C4E00/dl/yolov8_detect_lung/patient_index.json"

pattern = re.compile(r"^(.+)_(\d{4})(_neg)?$")
patient_dict = defaultdict(list)

for img_path in sorted(Path(IMAGES_DIR).glob("*.jpg")):
    stem  = img_path.stem
    match = pattern.match(stem)
    if not match:
        continue

    series_uid = match.group(1)
    slice_idx  = int(match.group(2))
    lbl_path   = Path(LABELS_DIR) / (stem + ".txt")
    has_nodule = lbl_path.exists() and lbl_path.read_text().strip() != ""

    patient_dict[series_uid].append({
        "img":        str(img_path),
        "lbl":        str(lbl_path),
        "slice_idx":  slice_idx,
        "has_nodule": has_nodule,
    })

for uid in patient_dict:
    patient_dict[uid].sort(key=lambda x: x["slice_idx"])

total_slices  = sum(len(v) for v in patient_dict.values())
nodule_slices = sum(sum(1 for s in v if s["has_nodule"]) for v in patient_dict.values())

print(f"Series:        {len(patient_dict)}")
print(f"Total slices:  {total_slices}")
print(f"Nodule slices: {nodule_slices} ({nodule_slices/total_slices*100:.1f}%)")

with open(OUTPUT_JSON, "w") as f:
    json.dump(patient_dict, f)

print(f"Saved → {OUTPUT_JSON}")
