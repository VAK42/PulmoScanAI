"""
lung_report_api.py
------------------
FastAPI backend cho hệ thống đọc phim phổi AI.
LLM backend: Google Gemini (miễn phí, không cần credit card)

Endpoints:
  POST /analyze   — upload ảnh → model → báo cáo LLM đầu tiên
  POST /chat      — tiếp tục hỏi LLM về ca bệnh
  GET  /          — serve UI
  GET  /health    — kiểm tra server

Chạy:
  export GEMINI_API_KEY=AIza...
  uvicorn lung_report_api:app --reload --port 8000
"""

import os
import uuid
import base64
import shutil
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel
from openai import OpenAI

from model_inference import run_inference, run_patient_mode, MOCK_MODE
from pdf_report import generate_pdf_report

# ──────────────────────────────────────────────
# SETUP
# ──────────────────────────────────────────────
app = FastAPI(title="Lung AI Report API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

STATIC_DIR = Path("static")
STATIC_DIR.mkdir(exist_ok=True)

# Gemini client — dùng OpenAI-compatible endpoint của Google
gemini_client = OpenAI(
    api_key="ollama",
    base_url="http://localhost:11434/v1",
)
GEMINI_MODEL = "qwen2.5:7b"

# Session store: session_id -> {"messages": [...]}
sessions: dict = {}

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}

# ──────────────────────────────────────────────
# SYSTEM PROMPT
# ──────────────────────────────────────────────
SYSTEM_PROMPT = """CRITICAL INSTRUCTION: You MUST respond ENTIRELY in Vietnamese (tiếng Việt). Do NOT use Chinese, English, or any other language. Every single word must be in Vietnamese.

Bạn là trợ lý AI hỗ trợ bác sĩ đọc phim phổi tại bệnh viện Việt Nam.

Vai trò:
- Phân tích và giải thích kết quả từ model AI phân loại ảnh phổi (EfficientNet-B4)
- Trả lời câu hỏi của bác sĩ về ca bệnh cụ thể
- Gợi ý các bước lâm sàng tiếp theo phù hợp

Nguyên tắc bắt buộc:
1. Luôn dùng tiếng Việt, ngôn ngữ y khoa đơn giản, dễ hiểu
2. KHÔNG đưa ra chẩn đoán xác định — đây là công cụ HỖ TRỢ sàng lọc
3. Luôn nhắc nhở bác sĩ xác nhận bằng lâm sàng và xét nghiệm bổ sung
4. Trích dẫn chỉ số confidence cụ thể khi phân tích
5. Nếu model có uncertainty cao (confidence < 70%), nêu rõ giới hạn này

Cấu trúc báo cáo đầu tiên gồm 4 phần:
1. **Tóm tắt kết quả** — label, confidence, phân bố xác suất
2. **Nhận định lâm sàng** — ý nghĩa của kết quả trong bối cảnh y khoa
3. **Lưu ý về GradCAM** — vùng model tập trung, có hợp lý về giải phẫu không
4. **Đề xuất bước tiếp theo** — xét nghiệm, chẩn đoán hình ảnh bổ sung nên làm

Khi trả lời câu hỏi follow-up: súc tích, đúng trọng tâm, không lặp lại toàn bộ báo cáo."""


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def call_gemini(messages: list, max_tokens: int = 1200) -> str:
    """Gọi Ollama API. System prompt được thêm vào đầu messages."""
    full_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

    # Thêm reminder tiếng Việt vào cuối để Qwen không bị chuyển sang tiếng Trung
    reminded_messages = full_messages + [{
        "role": "user",
        "content": "(Nhắc nhở quan trọng: Toàn bộ câu trả lời phải viết bằng tiếng Việt, tuyệt đối không dùng tiếng Trung hoặc tiếng Anh.)"
    }]

    response = gemini_client.chat.completions.create(
        model=GEMINI_MODEL,
        max_tokens=max_tokens,
        messages=reminded_messages,
    )
    return response.choices[0].message.content


def build_patient_context(result: dict, filename: str) -> str:
    """Tạo context string mô tả ca bệnh để inject vào LLM."""
    probs = result["probabilities"]
    top_slices = result.get("top_slices", [filename])
    num_slices = result.get("num_slices", 1)

    lines = [
        "=== THÔNG TIN CA BỆNH ===",
        f"File: {filename}",
        f"Số lát cắt phân tích: {num_slices}",
        f"Thời gian inference: {result.get('inference_time_ms', 0)} ms",
        "",
        "=== KẾT QUẢ MODEL ===",
        f"Chẩn đoán sơ bộ: {result['label'].upper()} ({result['confidence']*100:.1f}%)",
        "",
        "Phân bố xác suất:",
        f"  - Ung thư (cancer):    {probs['cancer']*100:.1f}%",
        f"  - Lành tính (benign):  {probs['benign']*100:.1f}%",
        f"  - Nhiễm trùng:         {probs['infection']*100:.1f}%",
        f"  - Bình thường:         {probs['normal']*100:.1f}%",
        "",
        f"Top slices nghi ngờ nhất: {', '.join(top_slices[:5])}",
        "",
        "=== THÔNG TIN MODEL ===",
        "Model: EfficientNet-B4",
        "Trained on: LUNA16 (CT), NIH ChestXray14, Shenzhen TB",
        "Test accuracy: 84.4% | Cancer F1: 0.91 | Benign F1: 0.97",
        "",
        "LƯU Ý: Cancer/benign được học từ CT scan. Nếu input là X-ray, "
        "độ tin cậy với 2 nhóm này thấp hơn.",
    ]

    if MOCK_MODE:
        lines.append("\n[MOCK MODE — kết quả giả, chỉ dùng để test UI]")

    return "\n".join(lines)


# ──────────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────────

@app.get("/")
async def serve_ui():
    ui_path = STATIC_DIR / "index.html"
    if not ui_path.exists():
        return HTMLResponse("<h2>Đặt file index.html vào thư mục static/</h2>", status_code=404)
    return FileResponse(ui_path)


@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    """Upload ảnh -> chạy model -> gọi Gemini -> trả về báo cáo + session_id."""

    # Kiểm tra định dạng
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Định dạng không hỗ trợ: {suffix}. Dùng: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Lưu file tạm
    session_id = str(uuid.uuid4())
    upload_path = UPLOAD_DIR / f"{session_id}{suffix}"
    with upload_path.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    # Chạy model
    try:
        result = run_inference(str(upload_path))
    except Exception as e:
        upload_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Lỗi model: {str(e)}")

    # Encode GradCAM thành base64
    gradcam_b64 = None
    gradcam_path = result.get("gradcam_path")
    if gradcam_path and Path(gradcam_path).exists():
        with open(gradcam_path, "rb") as gf:
            gradcam_b64 = base64.b64encode(gf.read()).decode()

    # Tạo patient context
    patient_context = build_patient_context(result, file.filename)

    # Gọi Gemini sinh báo cáo đầu tiên
    initial_message = {
        "role": "user",
        "content": (
            f"Đây là kết quả phân tích ảnh phổi vừa được upload:\n\n"
            f"{patient_context}\n\n"
            "Hãy sinh báo cáo theo cấu trúc 4 phần đã được hướng dẫn."
        )
    }

    try:
        report_text = call_gemini([initial_message], max_tokens=1200)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi Gemini API: {str(e)}")

    # Lưu session
    sessions[session_id] = {
        "messages": [
            initial_message,
            {"role": "assistant", "content": report_text},
        ],
        "result":            result,
        "filename":          file.filename,
        "gradcam_path":      gradcam_path,
        "top_slices_scores": None,
    }

    return {
        "session_id":        session_id,
        "label":             result["label"],
        "confidence":        result["confidence"],
        "probabilities":     result["probabilities"],
        "num_slices":        result.get("num_slices", 1),
        "top_slices":        result.get("top_slices", [file.filename]),
        "inference_time_ms": result.get("inference_time_ms", 0),
        "report":            report_text,
        "gradcam_b64":       gradcam_b64,
        "mock_mode":         MOCK_MODE,
    }


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.post("/chat")
async def chat(req: ChatRequest):
    """Tiếp tục hỏi Gemini về ca bệnh hiện tại."""
    session = sessions.get(req.session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session không tồn tại hoặc đã hết hạn. Vui lòng upload ảnh mới."
        )

    # Thêm câu hỏi của bác sĩ
    session["messages"].append({"role": "user", "content": req.message})

    try:
        reply = call_gemini(session["messages"], max_tokens=800)
    except Exception as e:
        session["messages"].pop()  # rollback nếu lỗi
        raise HTTPException(status_code=500, detail=f"Lỗi Gemini API: {str(e)}")

    # Lưu reply
    session["messages"].append({"role": "assistant", "content": reply})

    return {"reply": reply}


@app.post("/analyze-folder")
async def analyze_folder(files: list[UploadFile] = File(...)):
    """
    Upload nhiều ảnh (cả folder) → chạy patient mode → top 5 slice nghi ngờ nhất.
    """
    if not files:
        raise HTTPException(status_code=400, detail="Không có file nào được upload")

    if len(files) > 500:
        raise HTTPException(status_code=400, detail="Tối đa 500 ảnh mỗi lần")

    # Lưu tất cả file tạm
    session_id  = str(uuid.uuid4())
    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    saved_paths = []
    for uf in files:
        suffix = Path(uf.filename).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            continue
        dest = session_dir / Path(uf.filename).name
        with dest.open("wb") as f:
            shutil.copyfileobj(uf.file, f)
        saved_paths.append(str(dest))

    if not saved_paths:
        raise HTTPException(status_code=400, detail="Không có ảnh hợp lệ")

    # Chạy patient mode
    try:
        result = run_patient_mode(saved_paths)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi model: {str(e)}")

    # Encode GradCAM của slice nghi ngờ nhất
    gradcam_b64 = None
    gradcam_path = result.get("gradcam_path")
    if gradcam_path and Path(gradcam_path).exists():
        with open(gradcam_path, "rb") as gf:
            gradcam_b64 = base64.b64encode(gf.read()).decode()

    # Tạo patient context cho LLM
    patient_context = build_patient_context(result, f"Folder ({len(saved_paths)} slices)")

    # Thêm thông tin top 5 vào context
    top5_info = "\n=== TOP 5 SLICE NGHI NGỜ NHẤT ===\n"
    for i, s in enumerate(result.get("top_slices_scores", []), 1):
        top5_info += f"  {i}. {s['name']} — {s['label']} {s['confidence']}%\n"
    patient_context += top5_info

    initial_message = {
        "role": "user",
        "content": (
            f"Đây là kết quả phân tích folder CT phổi ({len(saved_paths)} lát cắt):\n\n"
            f"{patient_context}\n\n"
            "Hãy sinh báo cáo theo cấu trúc 4 phần, chú ý đây là phân tích toàn bộ "
            "series CT chứ không phải ảnh đơn lẻ."
        )
    }

    try:
        report_text = call_gemini([initial_message], max_tokens=1400)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi Gemini API: {str(e)}")

    sessions[session_id] = {
        "messages": [
            initial_message,
            {"role": "assistant", "content": report_text},
        ],
        "result":            result,
        "filename":          f"Folder ({len(saved_paths)} slices)",
        "gradcam_path":      gradcam_path,
        "top_slices_scores": result.get("top_slices_scores"),
    }

    return {
        "session_id":        session_id,
        "label":             result["label"],
        "confidence":        result["confidence"],
        "probabilities":     result["probabilities"],
        "num_slices":        result["num_slices"],
        "top_slices":        result["top_slices"],
        "top_slices_scores": result.get("top_slices_scores", []),
        "inference_time_ms": result.get("inference_time_ms", 0),
        "report":            report_text,
        "gradcam_b64":       gradcam_b64,
        "mock_mode":         MOCK_MODE,
    }



async def clear_session(session_id: str):
    sessions.pop(session_id, None)
    return {"status": "ok"}


@app.get("/report/{session_id}")
async def download_report(session_id: str):
    """
    Sinh PDF báo cáo từ session hiện tại và trả về file download.
    """
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(
            status_code=404,
            detail="Session không tồn tại. Vui lòng upload ảnh mới."
        )

    # Lấy báo cáo LLM từ message đầu tiên của assistant
    report_text = ""
    for msg in session["messages"]:
        if msg["role"] == "assistant":
            report_text = msg["content"]
            break

    result   = session.get("result", {})
    filename = session.get("filename", "unknown")

    try:
        pdf_bytes = generate_pdf_report(
            result            = result,
            report_text       = report_text,
            filename          = filename,
            gradcam_path      = session.get("gradcam_path"),
            top_slices_scores = session.get("top_slices_scores"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi tạo PDF: {str(e)}")

    safe_name = filename.replace(" ", "_").replace("/", "_")
    pdf_name  = f"lung_report_{safe_name}_{session_id[:8]}.pdf"

    return Response(
        content     = pdf_bytes,
        media_type  = "application/pdf",
        headers     = {"Content-Disposition": f'attachment; filename="{pdf_name}"'},
    )



async def health():
    return {
        "status":          "ok",
        "llm_backend":     GEMINI_MODEL,
        "mock_mode":       MOCK_MODE,
        "active_sessions": len(sessions),
    }