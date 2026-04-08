"""
model_inference.py
"""

import os
import time
import random
import numpy as np
from pathlib import Path
from typing import Optional, List

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
MOCK_MODE  = False
MODEL_PATH = "/media/truong/01DBB45ECE0C4E00/dl/EfficientNetB2_yte/outputs/checkpoints/best.pth"
PROJECT_DIR = "/media/truong/01DBB45ECE0C4E00/dl/EfficientNetB2_yte"
INPUT_SIZE = 224
GRADCAM_OUTPUT_DIR = Path("outputs/gradcam")
GRADCAM_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

LABELS = ["cancer", "benign", "infection", "normal"]
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}

# ──────────────────────────────────────────────
# GRADCAM
# ──────────────────────────────────────────────
class GradCAM:
    def __init__(self, model, target_layer):
        self.model        = model
        self.target_layer = target_layer
        self.gradients    = None
        self.activations  = None
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()
        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()
        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)

    def generate(self, img_tensor, class_idx=None):
        import torch.nn.functional as F
        self.model.eval()
        img_tensor.requires_grad = True
        output = self.model(img_tensor)
        if class_idx is None:
            class_idx = output.argmax(dim=1).item()
        self.model.zero_grad()
        output[0, class_idx].backward()
        weights = self.gradients.mean(dim=(2, 3), keepdim=True)
        cam = (weights * self.activations).sum(dim=1, keepdim=True)
        import torch.nn.functional as F
        cam = F.relu(cam).squeeze().cpu().numpy()
        cam -= cam.min()
        if cam.max() > 0:
            cam /= cam.max()
        return cam, class_idx


# ──────────────────────────────────────────────
# LOAD MODEL
# ──────────────────────────────────────────────
_model = None

def _load_model():
    global _model
    if _model is not None:
        return _model

    if MOCK_MODE:
        _model = "mock"
        return _model

    import sys
    import torch

    # Import create_model từ project gốc để giữ đúng architecture ModelWithHead
    if PROJECT_DIR not in sys.path:
        sys.path.insert(0, PROJECT_DIR)

    from model import create_model
    import config as cfg

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model = create_model(
        model_name  = cfg.MODEL_NAME,   # "efficientnet_b4"
        num_classes = cfg.NUM_CLASSES,  # 4
        pretrained  = False,
        dropout     = 0.3,
    )

    ckpt = torch.load(MODEL_PATH, map_location=device)
    model.load_state_dict(ckpt["model_state"])
    model.eval().to(device)

    print(f"[Model] {cfg.MODEL_NAME} loaded — "
          f"epoch={ckpt.get('epoch')}, "
          f"val_acc={ckpt.get('val_acc', 0):.4f}, "
          f"device={device}")

    _model = {"model": model, "device": device}
    return _model


# ──────────────────────────────────────────────
# SINGLE IMAGE INFERENCE
# ──────────────────────────────────────────────
def run_inference(image_path):
    import torch
    import torch.nn.functional as F
    from torchvision import transforms
    from PIL import Image

    model_dict = _load_model()
    t0 = time.time()

    if model_dict == "mock":
        return _mock_inference(image_path, t0)

    model  = model_dict["model"]
    device = model_dict["device"]

    transform = transforms.Compose([
        transforms.Resize((INPUT_SIZE, INPUT_SIZE)),  # 224x224
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std =[0.229, 0.224, 0.225],
        ),
    ])

    img    = Image.open(image_path).convert("RGB")
    tensor = transform(img).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(tensor)
        probs   = F.softmax(outputs, dim=1)[0]

    probs_np      = probs.cpu().numpy()
    label_idx     = int(probs_np.argmax())
    label         = LABELS[label_idx]
    confidence    = float(probs_np[label_idx])
    probabilities = {l: float(p) for l, p in zip(LABELS, probs_np)}

    gradcam_path = _generate_gradcam(model, tensor, label_idx, image_path, img)

    return {
        "label":             label,
        "confidence":        confidence,
        "probabilities":     probabilities,
        "gradcam_path":      gradcam_path,
        "num_slices":        1,
        "top_slices":        [os.path.basename(image_path)],
        "inference_time_ms": int((time.time() - t0) * 1000),
    }


# ──────────────────────────────────────────────
# PATIENT MODE — folder nhiều slice, lọc top 5
# ──────────────────────────────────────────────
def run_patient_mode(image_paths):
    if not image_paths:
        raise ValueError("Không có ảnh nào")

    t0 = time.time()
    results = []

    for path in image_paths:
        try:
            r = run_inference(path)
            r["_path"] = path
            results.append(r)
        except Exception as e:
            print(f"[PatientMode] Bỏ qua {path}: {e}")

    if not results:
        raise ValueError("Tất cả ảnh đều lỗi")

    # Tổng hợp xác suất trung bình
    avg_probs = {l: 0.0 for l in LABELS}
    for r in results:
        for l in LABELS:
            avg_probs[l] += r["probabilities"][l]
    n = len(results)
    avg_probs = {l: v / n for l, v in avg_probs.items()}

    best_label      = max(avg_probs, key=avg_probs.get)
    best_confidence = avg_probs[best_label]

    # Sort theo confidence của best_label, lấy top 5
    top5 = sorted(
        results,
        key=lambda r: r["probabilities"][best_label],
        reverse=True
    )[:5]

    return {
        "label":             best_label,
        "confidence":        best_confidence,
        "probabilities":     avg_probs,
        "gradcam_path":      top5[0].get("gradcam_path"),
        "num_slices":        n,
        "top_slices":        [os.path.basename(r["_path"]) for r in top5],
        "top_slices_scores": [
            {
                "name":       os.path.basename(r["_path"]),
                "confidence": round(r["probabilities"][best_label] * 100, 1),
                "label":      r["label"],
            }
            for r in top5
        ],
        "inference_time_ms": int((time.time() - t0) * 1000),
    }


def collect_images(folder_path):
    folder = Path(folder_path)
    return sorted([
        str(p) for p in folder.iterdir()
        if p.suffix.lower() in IMAGE_EXTENSIONS
    ])


# ──────────────────────────────────────────────
# GRADCAM GENERATOR
# ──────────────────────────────────────────────
def _generate_gradcam(model, tensor, label_idx, image_path, pil_img):
    import cv2
    from PIL import Image as PILImage

    try:
        # ModelWithHead: target layer là conv_head bên trong backbone
        target_layer = model.backbone.conv_head
        gradcam      = GradCAM(model=model, target_layer=target_layer)
        tensor_grad  = tensor.clone().requires_grad_(True)
        cam, _       = gradcam.generate(tensor_grad, class_idx=label_idx)

        h, w         = pil_img.size[1], pil_img.size[0]
        cam_resized  = cv2.resize(cam, (w, h))
        heatmap      = cv2.applyColorMap(
            (cam_resized * 255).astype(np.uint8), cv2.COLORMAP_JET
        )
        heatmap      = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
        original     = np.array(pil_img.resize((w, h)))
        overlay      = (0.55 * original + 0.45 * heatmap).astype(np.uint8)

        out_path = GRADCAM_OUTPUT_DIR / f"gradcam_{Path(image_path).stem}.png"
        PILImage.fromarray(overlay).save(out_path)
        return str(out_path)

    except Exception as e:
        print(f"[GradCAM] Lỗi: {e}")
        return None


# ──────────────────────────────────────────────
# MOCK
# ──────────────────────────────────────────────
def _mock_inference(image_path, t0):
    time.sleep(0.3)
    raw   = np.random.dirichlet(alpha=[5, 1, 1, 1])
    probs = {l: float(p) for l, p in zip(LABELS, raw)}
    best  = max(probs, key=probs.get)
    return {
        "label":             best,
        "confidence":        probs[best],
        "probabilities":     probs,
        "gradcam_path":      _mock_gradcam(image_path),
        "num_slices":        1,
        "top_slices":        [os.path.basename(image_path)],
        "inference_time_ms": int((time.time() - t0) * 1000),
    }


def _mock_gradcam(image_path):
    try:
        from PIL import Image, ImageFilter, ImageDraw
        img  = Image.open(image_path).convert("RGB").resize((224, 224))
        heat = Image.new("RGBA", (224, 224), (0, 0, 0, 0))
        draw = ImageDraw.Draw(heat)
        for _ in range(3):
            cx, cy = random.randint(50, 174), random.randint(50, 174)
            r = random.randint(20, 50)
            draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255, 50, 0, 110))
        heat   = heat.filter(ImageFilter.GaussianBlur(12))
        result = Image.alpha_composite(img.convert("RGBA"), heat)
        out    = GRADCAM_OUTPUT_DIR / f"gradcam_{Path(image_path).stem}.png"
        result.convert("RGB").save(out)
        return str(out)
    except Exception:
        return None