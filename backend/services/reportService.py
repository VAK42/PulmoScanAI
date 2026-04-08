import tempfile
import os
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from services import storageService
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from core.config import settings
def generateFindings(nodules: list) -> list:
  findings = []
  for i, nodule in enumerate(nodules):
    risk = nodule.get("riskScore", 0)
    diameter = nodule.get("diameterMm", 0)
    label = nodule.get("riskLabel", "benign")
    efficientLabel = nodule.get("efficientnetLabel")
    finding = f"Nodule {i + 1}: {diameter:.1f}mm Diameter -> "
    if label == "malignant":
      finding += f"Classified As Malignant With {risk * 100:.1f}% Risk Score! "
    else:
      finding += f"Classified As Benign With {risk * 100:.1f}% Risk Score! "
    if efficientLabel:
      finding += f"2D Analysis: {efficientLabel.capitalize()}. "
    if diameter < 6:
      finding += "Size Category: Sub-Centimeter!"
    elif diameter <= 8:
      finding += "Size Category: Intermediate (6-8mm)!"
    else:
      finding += "Size Category: Large (>8mm) -> Warrants Close Attention!"
    findings.append(finding)
  return findings
def generateDoctorAdvice(nodules: list, patientMeta: dict | None = None) -> str:
  if settings.groq_api_key:
    try:
      return _generateDoctorAdviceGroq(nodules, patientMeta)
    except Exception as e:
      print(f"Groq Fallback To Rule-Based: {e}")
  return _generateDoctorAdviceRuleBased(nodules, patientMeta)
def _generateDoctorAdviceGroq(nodules: list, patientMeta: dict | None = None) -> str:
  from groq import Groq
  client = Groq(api_key=settings.groq_api_key)
  if not nodules:
    noduleSummary = "No Pulmonary Nodules Were Detected In This Scan!"
  else:
    lines = []
    for i, n in enumerate(nodules):
      line = (
        f"Nodule {i+1}: Diameter={n.get('diameterMm', 0):.1f}mm -> "
        f"3D Risk Score={n.get('riskScore', 0)*100:.1f}% ({n.get('riskLabel', 'benign')})"
      )
      if n.get("efficientnetLabel"):
        line += (
          f", 2D EfficientNet Label={n['efficientnetLabel']}"
          f" (Cancer Probability={n.get('efficientnetCancer', 0)*100:.1f}%)"
        )
      lines.append(line)
    noduleSummary = "\n".join(lines)
  age = patientMeta.get("age", 0) if patientMeta else 0
  gender = patientMeta.get("gender", "Unknown") if patientMeta else "Unknown"
  smoking = patientMeta.get("smokingHistory", False) if patientMeta else False
  smokingYears = patientMeta.get("smokingYears", 0) if patientMeta else 0
  family = patientMeta.get("familyHistory", False) if patientMeta else False
  prompt = (
    f"You Are A Senior Pulmonologist Reviewing An AI-Assisted CT Lung Scan Report\n"
    f"Patient: Age {age}, Gender {gender}\n"
    f"Smoking History: {'Yes (' + str(smokingYears) + ' Years)' if smoking else 'No'}\n"
    f"Family History Of Lung Cancer: {'Yes' if family else 'No'}\n\n"
    f"AI Detection Results:\n{noduleSummary}\n\n"
    f"Write A Concise Clinical Recommendation (3-5 Sentences In English) For This Patient\n"
    f"Include: Risk Level Assessment, Immediate Next Steps, Follow-up Timeline, And Any Urgent Referrals Needed\n"
    f"Do Not Use Markdown Formatting. Be Direct & Professional!"
  )
  response = client.chat.completions.create(
    model=settings.groq_model,
    messages=[{"role": "user", "content": prompt}],
    max_tokens=300,
    temperature=0.3,
  )
  return response.choices[0].message.content.strip()
def _generateDoctorAdviceRuleBased(nodules: list, patientMeta: dict | None = None) -> str:
  if not nodules:
    return "No Nodules Detected! Routine Follow-up Recommended In 12 Months!"
  maxRisk = max(n.get("riskScore", 0) for n in nodules)
  age = patientMeta.get("age", 0) if patientMeta else 0
  smokingHistory = patientMeta.get("smokingHistory", False) if patientMeta else False
  familyHistory = patientMeta.get("familyHistory", False) if patientMeta else False
  efficientnetCancerMax = max((n.get("efficientnetCancer") or 0.0 for n in nodules), default=0.0)
  dualHighRisk = maxRisk > 0.5 and efficientnetCancerMax > 0.5
  riskModifier = ""
  if age > 50:
    riskModifier += " Patient Age Is Over 50 Which Increases Baseline Risk Category!"
  if smokingHistory:
    riskModifier += " Patient Has Smoking History Which Elevates Risk!"
  if familyHistory:
    riskModifier += " Family History Of Lung Cancer Is Present!"
  if dualHighRisk:
    riskModifier += f" Both 3D Risk Model ({maxRisk * 100:.1f}%) & 2D Slice Classifier ({efficientnetCancerMax * 100:.1f}%) Indicate Elevated Cancer Probability!"
  if maxRisk > 0.7 or dualHighRisk:
    advice = f"High Risk Detected -> Immediate Referral To A Pulmonologist Is Strongly Recommended -> Consider Pet-CT Scan For Further Evaluation!{riskModifier}"
  elif maxRisk >= 0.4:
    advice = f"Moderate Risk -> Follow-up CT Scan Recommended In 3 Months To Monitor Nodule Progression!{riskModifier}"
  else:
    advice = f"Low Risk -> Routine Follow-up CT Scan Recommended In 6 Months!{riskModifier}"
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
  ]
  if scanResult.get('noduleCount', 0) > 0:
    summaryItems.append(f"Nodules Detected: {scanResult.get('noduleCount', 0)}")
  summaryItems.extend([
    f"Highest Risk: {str(scanResult.get('highestRiskLabel', 'N/A')).capitalize()}",
    f"Overall Risk Score: {scanResult.get('overallRiskScore', 0) * 100:.1f}%"
  ])
  for item in summaryItems:
    c.drawString(35 * mm, yPos, item)
    yPos -= 6 * mm
  yPos -= 5 * mm
  c.setFont("Helvetica-Bold", 14)
  c.setFillColor(HexColor("#2d3748"))
  c.drawString(30 * mm, yPos, "Patient Profile")
  yPos -= 8 * mm
  c.setFont("Helvetica", 11)
  c.setFillColor(HexColor("#4a5568"))
  pMeta = scanResult.get("patientMeta", {})
  patientItems = [
    f"Patient Name: {scanResult.get('patientName', 'N/A')}",
    f"Age: {pMeta.get('age', 'N/A')}",
    f"Gender: {str(pMeta.get('gender', 'N/A')).capitalize()}",
    f"Smoking History: {'Yes' if pMeta.get('smokingHistory') else 'No'} ({pMeta.get('smokingYears', 0)} Years)",
    f"Family History: {'Yes' if pMeta.get('familyHistory') else 'No'}"
  ]
  for item in patientItems:
    c.drawString(35 * mm, yPos, item)
    yPos -= 6 * mm
  yPos -= 5 * mm
  c.setFont("Helvetica-Bold", 14)
  c.setFillColor(HexColor("#2d3748"))
  c.drawString(30 * mm, yPos, "Findings")
  yPos -= 8 * mm
  c.setFont("Helvetica", 10)
  c.setFillColor(HexColor("#4a5568"))
  findingsData = scanResult.get("findings", [])
  findings = []
  if isinstance(findingsData, dict) and findingsData.get("is2D"):
    if findingsData.get("isZip") and findingsData.get("topSlices"):
      findings = []
      for s in findingsData["topSlices"]:
        p = s.get("probabilities", {})
        findings.append(f"Top Slice #{s['sliceIdx']+1}:")
        findings.append(f"  Cancer: {p.get('cancer',0)*100:.1f}%, Benign: {p.get('benign',0)*100:.1f}%, Infection: {p.get('infection',0)*100:.1f}%, Normal: {p.get('normal',0)*100:.1f}%")
        findings.append(f"  Detected Nodules: {len(s.get('nodules',[]))}")
    else:
      p = findingsData.get("probabilities", {})
      findings = [f"Cancer: {p.get('cancer',0)*100:.1f}%, Benign: {p.get('benign',0)*100:.1f}%, Infection: {p.get('infection',0)*100:.1f}%, Normal: {p.get('normal',0)*100:.1f}%"]
  else:
    findings = findingsData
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