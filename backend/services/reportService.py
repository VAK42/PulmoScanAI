import os
import tempfile
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from services import storageService
def generateFindings(nodules: list) -> list:
  findings = []
  for i, nodule in enumerate(nodules):
    risk = nodule.get("riskScore", 0)
    diameter = nodule.get("diameterMm", 0)
    label = nodule.get("riskLabel", "benign")
    finding = f"Nodule {i + 1}: {diameter:.1f}mm Diameter ->"
    if label == "malignant":
      finding += f"Classified As Malignant With {risk * 100:.1f}% Risk Score! "
    else:
      finding += f"Classified As Benign With {risk * 100:.1f}% Risk Score! "
    if diameter < 6:
      finding += "Size Category: Sub-Centimeter!"
    elif diameter <= 8:
      finding += "Size Category: Intermediate (6-8mm)!"
    else:
      finding += "Size Category: Large (>8mm) -> Warrants Close Attention!"
    findings.append(finding)
  return findings
def generateDoctorAdvice(nodules: list, patientMeta: dict | None = None) -> str:
  if not nodules:
    return "No Nodules Detected! Routine Follow-up Recommended In 12 Months!"
  maxRisk = max(n.get("riskScore", 0) for n in nodules)
  maxDiameter = max(n.get("diameterMm", 0) for n in nodules)
  smokingHistory = patientMeta.get("smokingHistory", False) if patientMeta else False
  familyHistory = patientMeta.get("familyHistory", False) if patientMeta else False
  riskModifier = ""
  if smokingHistory:
    riskModifier += " Patient Has Smoking History Which Elevates Risk!"
  if familyHistory:
    riskModifier += " Family History Of Lung Cancer Is Present!"
  if maxRisk > 0.7:
    advice = f"HIGH RISK DETECTED. Immediate Referral To A Pulmonologist Is Strongly Recommended. Consider PET-CT Scan For Further Evaluation.{riskModifier}"
  elif maxRisk >= 0.4:
    advice = f"MODERATE RISK. Follow-up CT Scan Recommended In 3 Months To Monitor Nodule Progression.{riskModifier}"
  else:
    advice = f"LOW RISK. Routine Follow-up CT Scan Recommended In 6 Months.{riskModifier}"
  return advice
def getLungRadsCategory(diameterMm: float, riskScore: float) -> str:
  if diameterMm < 6:
    return "2"
  elif diameterMm <= 8:
    return "3"
  elif riskScore > 0.7:
    return "4B"
  else:
    return "4A"
async def generatePdf(scanResult: dict, watermark: bool = False) -> str:
  tmpDir = tempfile.mkdtemp()
  suffix = "watermarked" if watermark else "clean"
  filename = f"{scanResult.get('scanId', 'unknown')}.{suffix}.pdf"
  localPath = os.path.join(tmpDir, filename)
  c = canvas.Canvas(localPath, pagesize=A4)
  width, height = A4
  c.setFont("Helvetica-Bold", 24)
  c.setFillColor(HexColor("#1a365d"))
  c.drawString(30 * mm, height - 30 * mm, "PulmoScanAI")
  c.setFont("Helvetica", 12)
  c.setFillColor(HexColor("#4a5568"))
  c.drawString(30 * mm, height - 38 * mm, "Analysis Report")
  c.setStrokeColor(HexColor("#3182ce"))
  c.setLineWidth(2)
  c.line(30 * mm, height - 42 * mm, width - 30 * mm, height - 42 * mm)
  yPos = height - 55 * mm
  c.setFont("Helvetica-Bold", 14)
  c.setFillColor(HexColor("#2d3748"))
  c.drawString(30 * mm, yPos, "Summary")
  yPos -= 8 * mm
  c.setFont("Helvetica", 11)
  c.setFillColor(HexColor("#4a5568"))
  summaryItems = [
    f"Scan ID: {scanResult.get('scanId', 'N/A')}",
    f"Nodules Detected: {scanResult.get('noduleCount', 0)}",
    f"Highest Risk: {scanResult.get('highestRiskLabel', 'N/A')}",
    f"Overall Risk Score: {scanResult.get('overallRiskScore', 0) * 100:.1f}%"
  ]
  for item in summaryItems:
    c.drawString(35 * mm, yPos, item)
    yPos -= 6 * mm
  yPos -= 5 * mm
  c.setFont("Helvetica-Bold", 14)
  c.setFillColor(HexColor("#2d3748"))
  c.drawString(30 * mm, yPos, "Findings")
  yPos -= 8 * mm
  c.setFont("Helvetica", 10)
  c.setFillColor(HexColor("#4a5568"))
  findings = scanResult.get("findings", [])
  for finding in findings:
    lines = _wrapText(finding, 90)
    for line in lines:
      if yPos < 40 * mm:
        c.showPage()
        yPos = height - 30 * mm
      c.drawString(35 * mm, yPos, line)
      yPos -= 5 * mm
    yPos -= 3 * mm
  yPos -= 5 * mm
  c.setFont("Helvetica-Bold", 14)
  c.setFillColor(HexColor("#2d3748"))
  c.drawString(30 * mm, yPos, "Clinical Recommendation")
  yPos -= 8 * mm
  c.setFont("Helvetica", 10)
  c.setFillColor(HexColor("#4a5568"))
  advice = scanResult.get("doctorAdvice", "")
  adviceLines = _wrapText(advice, 90)
  for line in adviceLines:
    if yPos < 40 * mm:
      c.showPage()
      yPos = height - 30 * mm
    c.drawString(35 * mm, yPos, line)
    yPos -= 5 * mm
  if watermark:
    c.saveState()
    c.setFont("Helvetica-Bold", 60)
    c.setFillColor(HexColor("#cccccc"))
    c.setFillAlpha(0.3)
    c.translate(width / 2, height / 2)
    c.rotate(45)
    c.drawCentredString(0, 0, "PulmoScanAI")
    c.restoreState()
  c.setFont("Helvetica", 8)
  c.setFillColor(HexColor("#a0aec0"))
  c.drawString(30 * mm, 15 * mm, "Generated By PulmoScan AI! This Report Is For Reference Only & Does Not Replace Professional Medical Advice!")
  c.save()
  storagePath = f"reports/{scanResult.get('scanId', 'unknown')}/{filename}"
  await storageService.uploadReport(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath
def _wrapText(text: str, maxChars: int) -> list:
  words = text.split()
  lines = []
  currentLine = ""
  for word in words:
    if len(currentLine) + len(word) + 1 <= maxChars:
      currentLine = f"{currentLine} {word}" if currentLine else word
    else:
      if currentLine:
        lines.append(currentLine)
      currentLine = word
  if currentLine:
    lines.append(currentLine)
  return lines if lines else [""]