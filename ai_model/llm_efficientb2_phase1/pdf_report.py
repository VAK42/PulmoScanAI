"""
pdf_report.py
-------------
Sinh báo cáo PDF từ kết quả model + báo cáo LLM.

Dùng: reportlab (pip install reportlab)
"""

import io
from datetime import datetime
from pathlib import Path
from typing import Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, Image as RLImage, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ──────────────────────────────────────────────
# MÀU SẮC
# ──────────────────────────────────────────────
DARK_BLUE  = colors.HexColor("#0a2540")
TEAL       = colors.HexColor("#00c4b4")
LIGHT_GREY = colors.HexColor("#f4f6f9")
MID_GREY   = colors.HexColor("#8a9bb0")
RED        = colors.HexColor("#e53e3e")
ORANGE     = colors.HexColor("#dd6b20")
BLUE       = colors.HexColor("#3182ce")
GREEN      = colors.HexColor("#38a169")
WHITE      = colors.white
BLACK      = colors.HexColor("#1a202c")

LABEL_COLORS = {
    "cancer":    (colors.HexColor("#fff5f5"), RED),
    "benign":    (colors.HexColor("#ebf8ff"), BLUE),
    "infection": (colors.HexColor("#fffaf0"), ORANGE),
    "normal":    (colors.HexColor("#f0fff4"), GREEN),
}

LABEL_VI = {
    "cancer":    "Ung thư",
    "benign":    "Lành tính",
    "infection": "Nhiễm trùng",
    "normal":    "Bình thường",
}

PAGE_W, PAGE_H = A4
MARGIN = 20 * mm


# ──────────────────────────────────────────────
# STYLES
# ──────────────────────────────────────────────
def _build_styles():
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "title",
            fontSize=20, textColor=WHITE, fontName="Helvetica-Bold",
            alignment=TA_CENTER, spaceAfter=2,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontSize=9, textColor=colors.HexColor("#a0c4d8"),
            fontName="Helvetica", alignment=TA_CENTER,
        ),
        "section_header": ParagraphStyle(
            "section_header",
            fontSize=11, textColor=DARK_BLUE, fontName="Helvetica-Bold",
            spaceBefore=10, spaceAfter=4,
            borderPad=4,
        ),
        "body": ParagraphStyle(
            "body",
            fontSize=9.5, textColor=BLACK, fontName="Helvetica",
            leading=15, alignment=TA_JUSTIFY, spaceAfter=4,
        ),
        "body_bold": ParagraphStyle(
            "body_bold",
            fontSize=9.5, textColor=BLACK, fontName="Helvetica-Bold",
            leading=15,
        ),
        "small": ParagraphStyle(
            "small",
            fontSize=8, textColor=MID_GREY, fontName="Helvetica",
            leading=12,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer",
            fontSize=8, textColor=RED, fontName="Helvetica-Bold",
            alignment=TA_CENTER, spaceBefore=4,
        ),
        "label_text": ParagraphStyle(
            "label_text",
            fontSize=18, fontName="Helvetica-Bold",
            alignment=TA_CENTER,
        ),
        "confidence_text": ParagraphStyle(
            "confidence_text",
            fontSize=11, fontName="Helvetica",
            alignment=TA_CENTER, textColor=MID_GREY,
        ),
    }
    return styles


# ──────────────────────────────────────────────
# HEADER (trang bìa dạng banner)
# ──────────────────────────────────────────────
def _header_table(styles, report_date):
    header_data = [[
        Paragraph("LUNG AI DIAGNOSTIC REPORT", styles["title"]),
    ]]
    sub_data = [[
        Paragraph(
            f"Hệ thống hỗ trợ đọc phim phổi · EfficientNet-B4 + AI · {report_date}",
            styles["subtitle"]
        )
    ]]

    w = PAGE_W - 2 * MARGIN

    header_table = Table(header_data, colWidths=[w])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DARK_BLUE),
        ("TOPPADDING",    (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 16),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 16),
        ("ROUNDEDCORNERS", [6]),
    ]))

    sub_table = Table(sub_data, colWidths=[w])
    sub_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0e3a5c")),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING",   (0, 0), (-1, -1), 16),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 16),
    ]))

    return [header_table, sub_table]


# ──────────────────────────────────────────────
# KẾT QUẢ MODEL (label + confidence + bars)
# ──────────────────────────────────────────────
def _result_section(styles, result):
    label      = result["label"]
    confidence = result["confidence"]
    probs      = result["probabilities"]
    bg, fg     = LABEL_COLORS.get(label, (LIGHT_GREY, BLACK))

    w = PAGE_W - 2 * MARGIN
    col1 = w * 0.38
    col2 = w * 0.62

    # --- Label box ---
    label_box = Table(
        [[
            Paragraph(f'<font color="{fg.hexval()}"><b>{LABEL_VI[label].upper()}</b></font>',
                      styles["label_text"]),
        ],
        [
            Paragraph(f'<font color="{MID_GREY.hexval()}">{confidence*100:.1f}% confidence</font>',
                      styles["confidence_text"]),
        ]],
        colWidths=[col1]
    )
    label_box.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), bg),
        ("TOPPADDING",    (0, 0), (-1, -1), 16),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [6]),
    ]))

    # --- Probability bars ---
    bar_rows = []
    order = ["cancer", "benign", "infection", "normal"]
    bar_total_w = col2 - 16

    for l in order:
        p     = probs[l]
        pct   = p * 100
        _, lc = LABEL_COLORS.get(l, (LIGHT_GREY, BLACK))
        fill  = max(int(bar_total_w * p), 1)

        bar_bg = Table([[""]], colWidths=[bar_total_w], rowHeights=[10])
        bar_bg.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#e8edf2")),
            ("ROUNDEDCORNERS", [4]),
            ("TOPPADDING",    (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))

        bar_fill = Table([[""]], colWidths=[fill], rowHeights=[10])
        bar_fill.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), lc),
            ("ROUNDEDCORNERS", [4]),
            ("TOPPADDING",    (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))

        bar_rows.append([
            Paragraph(f'<font color="{MID_GREY.hexval()}" size="8">{LABEL_VI[l]}</font>',
                      styles["small"]),
            bar_fill,
            Paragraph(f'<font size="8"><b>{pct:.1f}%</b></font>', styles["small"]),
        ])

    bars_table = Table(
        bar_rows,
        colWidths=[col2 * 0.30, col2 * 0.55, col2 * 0.15],
        rowHeights=[18] * 4
    )
    bars_table.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 2),
        ("TOPPADDING",    (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    combined = Table([[label_box, bars_table]], colWidths=[col1, col2])
    combined.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), LIGHT_GREY),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [8]),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#d0dae8")),
    ]))

    return combined


# ──────────────────────────────────────────────
# GRADCAM IMAGE
# ──────────────────────────────────────────────
def _gradcam_section(styles, gradcam_path, result):
    w = PAGE_W - 2 * MARGIN

    elements = []
    elements.append(Paragraph("Bản đồ kích hoạt GradCAM", styles["section_header"]))
    elements.append(HRFlowable(width=w, thickness=1, color=TEAL, spaceAfter=8))

    if gradcam_path and Path(gradcam_path).exists():
        img_w = w * 0.5
        img = RLImage(gradcam_path, width=img_w, height=img_w * 0.75)

        caption = Paragraph(
            f'<font color="{MID_GREY.hexval()}" size="8">'
            f'GradCAM — vùng sáng là nơi model tập trung khi đưa ra dự đoán '
            f'<b>{LABEL_VI[result["label"]]}</b>. '
            f'Bác sĩ cần xác nhận vùng này có phù hợp về giải phẫu không.'
            f'</font>',
            styles["body"]
        )

        img_table = Table(
            [[img, caption]],
            colWidths=[img_w + 8, w - img_w - 8]
        )
        img_table.setStyle(TableStyle([
            ("VALIGN",        (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING",   (0, 0), (0, 0),  0),
            ("RIGHTPADDING",  (0, 0), (0, 0),  8),
            ("LEFTPADDING",   (1, 0), (1, 0),  0),
        ]))
        elements.append(img_table)
    else:
        elements.append(Paragraph(
            "GradCAM không khả dụng cho ca này.", styles["small"]
        ))

    return elements


# ──────────────────────────────────────────────
# TOP 5 SLICES (patient mode)
# ──────────────────────────────────────────────
def _top5_section(styles, top_slices_scores):
    if not top_slices_scores:
        return []

    w = PAGE_W - 2 * MARGIN
    elements = []
    elements.append(Paragraph("Top 5 Lát Cắt Nghi Ngờ Nhất", styles["section_header"]))
    elements.append(HRFlowable(width=w, thickness=1, color=TEAL, spaceAfter=8))

    table_data = [[
        Paragraph("<b>#</b>",          styles["body_bold"]),
        Paragraph("<b>Tên slice</b>",  styles["body_bold"]),
        Paragraph("<b>Nhãn</b>",       styles["body_bold"]),
        Paragraph("<b>Confidence</b>", styles["body_bold"]),
    ]]

    for i, s in enumerate(top_slices_scores, 1):
        _, fg = LABEL_COLORS.get(s["label"], (LIGHT_GREY, BLACK))
        table_data.append([
            Paragraph(str(i), styles["body"]),
            Paragraph(s["name"], styles["small"]),
            Paragraph(
                f'<font color="{fg.hexval()}"><b>{LABEL_VI.get(s["label"], s["label"])}</b></font>',
                styles["body"]
            ),
            Paragraph(f'{s["confidence"]}%', styles["body"]),
        ])

    t = Table(
        table_data,
        colWidths=[w * 0.07, w * 0.52, w * 0.22, w * 0.19],
    )
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),   DARK_BLUE),
        ("TEXTCOLOR",     (0, 0), (-1, 0),   WHITE),
        ("BACKGROUND",    (0, 1), (-1, -1),  LIGHT_GREY),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1),  [WHITE, LIGHT_GREY]),
        ("GRID",          (0, 0), (-1, -1),  0.3, colors.HexColor("#d0dae8")),
        ("ALIGN",         (0, 0), (0, -1),   "CENTER"),
        ("ALIGN",         (3, 0), (3, -1),   "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1),  "MIDDLE"),
        ("TOPPADDING",    (0, 0), (-1, -1),  5),
        ("BOTTOMPADDING", (0, 0), (-1, -1),  5),
        ("LEFTPADDING",   (0, 0), (-1, -1),  6),
        ("FONTNAME",      (0, 0), (-1, 0),   "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1),  8.5),
        ("ROUNDEDCORNERS", [4]),
    ]))
    elements.append(t)
    return elements


# ──────────────────────────────────────────────
# LLM REPORT TEXT
# ──────────────────────────────────────────────
def _llm_report_section(styles, report_text):
    w = PAGE_W - 2 * MARGIN
    elements = []
    elements.append(Paragraph("Nhận Định Lâm Sàng (AI)", styles["section_header"]))
    elements.append(HRFlowable(width=w, thickness=1, color=TEAL, spaceAfter=8))

    # Parse markdown đơn giản
    for line in report_text.split("\n"):
        line = line.strip()
        if not line:
            elements.append(Spacer(1, 4))
            continue
        if line.startswith("### "):
            elements.append(Paragraph(line[4:], styles["section_header"]))
        elif line.startswith("## "):
            elements.append(Paragraph(line[3:], styles["section_header"]))
        elif line.startswith("# "):
            elements.append(Paragraph(line[2:], styles["section_header"]))
        elif line.startswith("**") and line.endswith("**"):
            elements.append(Paragraph(f"<b>{line[2:-2]}</b>", styles["body_bold"]))
        elif line.startswith("- ") or line.startswith("* "):
            txt = line[2:].replace("**", "<b>", 1).replace("**", "</b>", 1)
            elements.append(Paragraph(f"• {txt}", styles["body"]))
        else:
            txt = line.replace("**", "<b>", 1).replace("**", "</b>", 1)
            elements.append(Paragraph(txt, styles["body"]))

    return elements


# ──────────────────────────────────────────────
# META INFO TABLE (file, slices, model, date)
# ──────────────────────────────────────────────
def _meta_table(styles, result, filename, report_date):
    w = PAGE_W - 2 * MARGIN
    num_slices = result.get("num_slices", 1)
    inf_time   = result.get("inference_time_ms", 0)

    data = [
        ["File phân tích",   filename,            "Ngày báo cáo", report_date],
        ["Số lát cắt",       str(num_slices),      "Thời gian",    f"{inf_time} ms"],
        ["Model",            "EfficientNet-B4",   "Accuracy",     "84.4% (test set)"],
    ]

    t = Table(data, colWidths=[w*0.18, w*0.32, w*0.18, w*0.32])
    t.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, -1), LIGHT_GREY),
        ("BACKGROUND",    (2, 0), (2, -1), LIGHT_GREY),
        ("FONTNAME",      (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",      (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 8.5),
        ("GRID",          (0, 0), (-1, -1), 0.3, colors.HexColor("#d0dae8")),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 7),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


# ──────────────────────────────────────────────
# FOOTER DISCLAIMER
# ──────────────────────────────────────────────
def _footer(styles):
    w = PAGE_W - 2 * MARGIN
    disclaimer = Table([[
        Paragraph(
            "⚠ ĐÂY LÀ CÔNG CỤ HỖ TRỢ SÀNG LỌC — KHÔNG THAY THẾ CHẨN ĐOÁN LÂM SÀNG CỦA BÁC SĨ. "
            "Kết quả cần được xác nhận bằng thăm khám lâm sàng, xét nghiệm và chẩn đoán hình ảnh bổ sung.",
            styles["disclaimer"]
        )
    ]], colWidths=[w])
    disclaimer.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#fff5f5")),
        ("BOX",           (0, 0), (-1, -1), 1, RED),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("ROUNDEDCORNERS", [4]),
    ]))
    return disclaimer


# ──────────────────────────────────────────────
# MAIN: generate_pdf_report
# ──────────────────────────────────────────────
def generate_pdf_report(
    result:      dict,
    report_text: str,
    filename:    str,
    gradcam_path: Optional[str] = None,
    top_slices_scores: Optional[list] = None,
    output_path: Optional[str] = None,
) -> bytes:
    """
    Tạo PDF báo cáo và trả về bytes.
    Nếu output_path được cung cấp, lưu file luôn.

    Args:
        result:            dict từ run_inference() hoặc run_patient_mode()
        report_text:       báo cáo text từ LLM
        filename:          tên file gốc
        gradcam_path:      đường dẫn ảnh GradCAM (nếu có)
        top_slices_scores: list top 5 slice (patient mode)
        output_path:       nếu None → chỉ trả bytes, không lưu file
    """
    buffer = io.BytesIO()
    report_date = datetime.now().strftime("%d/%m/%Y %H:%M")

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN,  bottomMargin=MARGIN,
        title="Lung AI Diagnostic Report",
        author="Lung AI System",
    )

    styles   = _build_styles()
    story    = []
    w        = PAGE_W - 2 * MARGIN

    # 1. Header
    story.extend(_header_table(styles, report_date))
    story.append(Spacer(1, 10))

    # 2. Meta info
    story.append(Paragraph("Thông Tin Ca Bệnh", styles["section_header"]))
    story.append(HRFlowable(width=w, thickness=1, color=TEAL, spaceAfter=6))
    story.append(_meta_table(styles, result, filename, report_date))
    story.append(Spacer(1, 10))

    # 3. Kết quả model
    story.append(Paragraph("Kết Quả Phân Tích Model AI", styles["section_header"]))
    story.append(HRFlowable(width=w, thickness=1, color=TEAL, spaceAfter=6))
    story.append(_result_section(styles, result))
    story.append(Spacer(1, 10))

    # 4. Top 5 slices (chỉ patient mode)
    if top_slices_scores:
        story.extend(_top5_section(styles, top_slices_scores))
        story.append(Spacer(1, 10))

    # 5. GradCAM
    story.extend(_gradcam_section(styles, gradcam_path, result))
    story.append(Spacer(1, 10))

    # 6. LLM report
    story.extend(_llm_report_section(styles, report_text))
    story.append(Spacer(1, 14))

    # 7. Footer disclaimer
    story.append(_footer(styles))

    # Build PDF
    doc.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    # Lưu file nếu có output_path
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            f.write(pdf_bytes)

    return pdf_bytes