<!-- python scripts/02_prepare_labels.py \
    --csv_path /media/truong/01DBB45ECE0C4E00/dl/JSRT_Lung/nodules-in-chest-xrays-jsrt/jsrt_metadata.csv \
    --image_dir /media/truong/01DBB45ECE0C4E00/dl/JSRT_Lung/nodules-in-chest-xrays-jsrt/images/images \
    --output_dir data/jsrt_yolo


python scripts/03_make_yaml.py \
    --data_dir data/jsrt_yolo \
    --classes nodule \
    --output configs/jsrt.yaml



python /media/truong/01DBB45ECE0C4E00/dl/yolo_xquang/scripts/04_train.py \
    --config /media/truong/01DBB45ECE0C4E00/dl/yolo_xquang/dataset/data.yaml \
    --model yolov8s.pt \
    --imgsz 1280 \
    --batch 2 \
    --epochs 200

python scripts/05_evaluate.py \
    --weights runs/vindr/yolov8_nodule/weights/best.pt \
    --config configs/jsrt.yaml


python scripts/06_infer.py \
    --weights runs/vindr/yolov8_nodule/weights/best.pt \
    --source test.png \
    --conf 0.3 -->