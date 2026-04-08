import models.patientModel
import uuid as uuid_pkg
import tempfile
import os
from schemas.scanSchema import UploadResponse, ScanStatusResponse, ScanResult, NoduleResult, ScanSummary, LongitudinalEntry, ScanHistoryResponse
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.responses import RedirectResponse
from tasks.inferenceTask import inferScan
from sqlalchemy.orm import joinedload
from models.noduleModel import Nodule
from models.reportModel import Report
from sqlalchemy import select, desc
from services import storageService
from api.deps import getCurrentUser
from models.planModel import Plan
from models.userModel import User
from models.scanModel import Scan
from core.database import getDb
from typing import Optional
from datetime import date
from uuid import UUID

router = APIRouter(prefix="/scan", tags=["Scan"])


@router.get("/history", response_model=ScanHistoryResponse)
async def getScanHistory(page: int = 1, limit: int = 20, search: str = "", sortBy: str = "createdAt", sortOrder: str = "desc", user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  offset = (page - 1) * limit
  from sqlalchemy import func
  totalQuery = select(func.count(Scan.id)).where(Scan.userId == user.id)
  if search:
    totalQuery = totalQuery.where(Scan.originalFilename.ilike(f"%{search}%"))
  totalResult = await db.execute(totalQuery)
  total = totalResult.scalar_one()
  query = select(Scan).options(joinedload(Scan.patient)).where(Scan.userId == user.id)
  if search:
    query = query.where(Scan.originalFilename.ilike(f"%{search}%"))
  if sortOrder == "desc":
    query = query.order_by(Scan.createdAt.desc())
  else:
    query = query.order_by(Scan.createdAt.asc())
  result = await db.execute(query.offset(offset).limit(limit))
  scans = result.scalars().all()
  summaries = []
  for scan in scans:
    reportResult = await db.execute(select(Report).where(Report.scanId == scan.id))
    report = reportResult.scalar_one_or_none()
    summaries.append(ScanSummary(
      scanId=scan.id,
      originalFilename=scan.originalFilename,
      createdAt=scan.createdAt,
      status=scan.status,
      noduleCount=report.noduleCount if report else None,
      highestRiskLabel=report.highestRiskLabel if report else None,
      patientName=scan.patient.fullName if scan.patient else None
    ))
  return ScanHistoryResponse(scans=summaries, total=total)


@router.post("/upload", response_model=UploadResponse)
async def uploadScan(
  file: UploadFile = File(...),
  patientId: UUID = Form(...),
  diagnosticType: str = Form("3d"),
  linkedScanId: Optional[UUID] = Form(None),
  user: User = Depends(getCurrentUser),
  db: AsyncSession = Depends(getDb)
):
  patientResult = await db.execute(select(models.patientModel.Patient).where(models.patientModel.Patient.id == patientId, models.patientModel.Patient.userId == user.id))
  patient = patientResult.scalar_one_or_none()
  if not patient:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient Not Found!")

  filename = file.filename or "unknown"
  ext = os.path.splitext(filename)[1].lower()
  allowed = [".zip", ".dcm", ".png", ".jpg", ".jpeg", ".mhd"]
  if ext not in allowed:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported Format! Allowed: {', '.join(allowed)}")

  plan = user.plan
  if not plan:
    defaultPlanResult = await db.execute(select(Plan).where(Plan.isDefault == True))
    plan = defaultPlanResult.scalars().first()
  features = plan.features if plan else []

  if ext in [".dcm", ".png", ".jpg", ".jpeg", ".mhd"] and "2dAnalysis" not in (features or []):
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="2D Diagnostic Is Exclusive To Advanced Plans!")

  today = date.today()
  if user.lastScanResetDate != today:
    user.scansUsedToday = 0
    user.lastScanResetDate = today

  dailyLimit = plan.dailyScanLimit if plan else 2
  if user.scansUsedToday >= dailyLimit:
    planName = plan.nameEn if plan else "Default"
    raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=f"Daily Limit Reached For Your {planName} Plan!")

  if not linkedScanId:
    priorScanResult = await db.execute(
      select(Scan).where(Scan.patientId == patientId, Scan.status == "done").order_by(desc(Scan.createdAt)).limit(1)
    )
    priorScan = priorScanResult.scalar_one_or_none()
    if priorScan:
      linkedScanId = priorScan.id

  tmpDir = tempfile.mkdtemp()
  localPath = os.path.join(tmpDir, filename)
  bytesRead = 0
  maxSize = 50 * 1024 * 1024
  with open(localPath, "wb") as f:
    while chunk := await file.read(2 * 1024 * 1024):
      bytesRead += len(chunk)
      if bytesRead > maxSize:
        f.close()
        os.remove(localPath)
        os.rmdir(tmpDir)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File Size Exceeds 50MB Limit!")
      f.write(chunk)

  fileFormat = "zip" if ext == ".zip" else ext.replace(".", "")
  uniqueId = str(uuid_pkg.uuid4())
  storagePath = f"scans/{user.id}/{uniqueId}{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)

  scan = Scan(
    userId=user.id,
    patientId=patientId,
    originalFilename=filename,
    fileFormat=fileFormat,
    diagnosticType=diagnosticType,
    storagePath=storagePath,
    linkedScanId=linkedScanId
  )
  db.add(scan)
  user.scansUsedToday += 1
  user.scansUsedThisMonth += 1
  await db.commit()
  await db.refresh(scan)
  inferScan.delay(str(scan.id))
  return UploadResponse(scanId=scan.id, status="pending", estimatedWaitSeconds=60)


@router.get("/{scanId}/status", response_model=ScanStatusResponse)
async def getScanStatus(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")
  return ScanStatusResponse(scanId=scan.id, status=scan.status, errorMessage=scan.errorMessage)


@router.get("/{scanId}/result", response_model=ScanResult)
async def getScanResult(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).options(joinedload(Scan.patient)).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")

  nodulesResult = await db.execute(select(Nodule).where(Nodule.scanId == scanId))
  nodulesList = nodulesResult.scalars().all()
  reportResult = await db.execute(select(Report).where(Report.scanId == scanId))
  report = reportResult.scalar_one_or_none()

  nodules = [
    NoduleResult(
      id=n.id,
      bboxX1=n.bboxX1, bboxY1=n.bboxY1, bboxZ1=n.bboxZ1,
      bboxX2=n.bboxX2, bboxY2=n.bboxY2, bboxZ2=n.bboxZ2,
      centerXMm=n.centerXMm, centerYMm=n.centerYMm, centerZMm=n.centerZMm,
      diameterMm=n.diameterMm, detectionScore=n.detectionScore,
      riskScore=n.riskScore, riskLabel=n.riskLabel,
      growthRateMmPerMonth=n.growthRateMmPerMonth,
      efficientnetLabel=n.efficientnetLabel,
      efficientnetCancer=n.efficientnetCancer,
      efficientnetBenign=n.efficientnetBenign,
      efficientnetInfection=n.efficientnetInfection,
      efficientnetNormal=n.efficientnetNormal,
      gradCamUrlAxial=await storageService.getSignedUrl(n.gradCamAxialPath) if n.gradCamAxialPath else None,
      gradCamUrlCoronal=await storageService.getSignedUrl(n.gradCamCoronalPath) if n.gradCamCoronalPath else None,
      gradCamUrlSagittal=await storageService.getSignedUrl(n.gradCamSagittalPath) if n.gradCamSagittalPath else None,
      rawPatchUrl=await storageService.getSignedUrl(n.rawPatchPath) if n.rawPatchPath else None,
      gradCamVolumeUrl=await storageService.getSignedUrl(n.gradCamVolumePath) if n.gradCamVolumePath else None,
      isotropicSpacing=n.isotropicSpacing,
      yoloDetectionUrl=await storageService.getSignedUrl(n.yoloDetectionPath) if n.yoloDetectionPath else None,
    )
    for n in nodulesList
  ]

  findings = report.findingsJson if report else {}
  if isinstance(findings, dict) and "gradCamPath" in findings:
    if "probabilities" not in findings:
      findings["probabilities"] = {}
    findings["probabilities"]["gradCamUrl"] = await storageService.getSignedUrl(findings["gradCamPath"])
    if findings.get("originalPath"):
      findings["probabilities"]["originalUrl"] = await storageService.getSignedUrl(findings["originalPath"])
    if findings.get("structuralPath"):
      findings["probabilities"]["structuralUrl"] = await storageService.getSignedUrl(findings["structuralPath"])
    if findings.get("circledPath"):
      findings["probabilities"]["circledUrl"] = await storageService.getSignedUrl(findings["circledPath"])
    if findings.get("yoloDetectionPath"):
      findings["probabilities"]["yoloDetectionUrl"] = await storageService.getSignedUrl(findings["yoloDetectionPath"])

  if isinstance(findings, dict) and findings.get("topSlices"):
    for s in findings["topSlices"]:
      if "probabilities" not in s:
        s["probabilities"] = {}
      if s.get("gradCamPath"):
        s["probabilities"]["gradCamUrl"] = await storageService.getSignedUrl(s["gradCamPath"])
      if s.get("originalPath"):
        s["probabilities"]["originalUrl"] = await storageService.getSignedUrl(s["originalPath"])
      if s.get("structuralPath"):
        s["probabilities"]["structuralUrl"] = await storageService.getSignedUrl(s["structuralPath"])
      if s.get("circledPath"):
        s["probabilities"]["circledUrl"] = await storageService.getSignedUrl(s["circledPath"])
      if s.get("yoloDetectionPath"):
        s["probabilities"]["yoloDetectionUrl"] = await storageService.getSignedUrl(s["yoloDetectionPath"])

  from models.patientModel import Patient
  from datetime import datetime, timezone
  patientMeta = None
  if scan.patient:
    age = (datetime.now(timezone.utc).year - scan.patient.dateOfBirth.year) if scan.patient.dateOfBirth else 0
    patientMeta = {
      "age": age,
      "gender": scan.patient.gender or "Unknown",
      "smokingHistory": scan.patient.smokingHistory or False,
      "smokingYears": scan.patient.smokingYears or 0,
      "familyHistory": scan.patient.familyHistory or False,
    }

  objMeshUrl = None
  if report and report.objMeshPath:
    try:
      objMeshUrl = await storageService.getSignedUrl(report.objMeshPath)
    except Exception:
      objMeshUrl = None

  return ScanResult(
    scanId=scan.id,
    status=scan.status,
    createdAt=scan.createdAt,
    patientName=scan.patient.fullName if scan.patient else "Unknown",
    noduleCount=report.noduleCount if report else len(nodulesList),
    linkedScanId=scan.linkedScanId,
    lungRadsCategory=report.lungRadsCategory if report else None,
    highestRiskLabel=report.highestRiskLabel if report else None,
    overallRiskScore=report.overallRiskScore if report else None,
    findings=findings,
    doctorAdvice=report.doctorAdvice if report else None,
    patientMeta=patientMeta,
    volumeDepth=scan.volumeDepth,
    volumeHeight=scan.volumeHeight,
    volumeWidth=scan.volumeWidth,
    objMeshUrl=objMeshUrl,
    nodulesJson3d=report.nodulesJson3d if report else None,
    nodules=nodules,
  )


@router.get("/{scanId}/gradcam/{noduleId}/{plane}")
async def getGradCam(scanId: UUID, noduleId: UUID, plane: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Nodule).where(Nodule.id == noduleId, Nodule.scanId == scanId))
  nodule = result.scalar_one_or_none()
  if not nodule:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nodule Not Found!")
  pathMap = {
    "axial": nodule.gradCamAxialPath,
    "coronal": nodule.gradCamCoronalPath,
    "sagittal": nodule.gradCamSagittalPath
  }
  storagePath = pathMap.get(plane)
  if not storagePath:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid Plane!")
  signedUrl = await storageService.getSignedUrl(storagePath)
  return RedirectResponse(url=signedUrl)


@router.get("/{scanId}/gradcam2d")
async def getGradCam2D(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  reportResult = await db.execute(select(Report).where(Report.scanId == scanId))
  report = reportResult.scalar_one_or_none()
  if not report or not report.findingsJson:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report Not Found!")
  gradCamPath = report.findingsJson.get("gradCamPath")
  if not gradCamPath:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="2D Grad-CAM Not Found!")
  signedUrl = await storageService.getSignedUrl(gradCamPath)
  return RedirectResponse(url=signedUrl)


@router.get("/{scanId}/reportPdf")
async def getReportPdf(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Report).where(Report.scanId == scanId))
  report = result.scalar_one_or_none()
  if not report:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report Not Found!")
  features = user.plan.features if user.plan else []
  hasCleanFeature = "cleanPdf" in (features or [])
  pdfPath = report.pdfPathClean if hasCleanFeature else report.pdfPathWatermarked
  if not pdfPath:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF Not Available!")
  signedUrl = await storageService.getReportSignedUrl(pdfPath)
  return RedirectResponse(url=signedUrl)


@router.delete("/{scanId}")
async def deleteScan(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")
  if scan.storagePath:
    await storageService.deleteFile(scan.storagePath)
  await db.delete(scan)
  await db.commit()
  return {"detail": "Scan Deleted!"}


@router.get("/{scanId}/longitudinal", response_model=list[LongitudinalEntry])
async def getLongitudinalChain(scanId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  chain = []
  currentId = scanId
  visited = set()
  while currentId and currentId not in visited:
    visited.add(currentId)
    scanResult = await db.execute(select(Scan).where(Scan.id == currentId, Scan.userId == user.id))
    scan = scanResult.scalar_one_or_none()
    if not scan:
      break
    nodulesResult = await db.execute(select(Nodule).where(Nodule.scanId == currentId))
    nodulesList = nodulesResult.scalars().all()
    reportResult = await db.execute(select(Report).where(Report.scanId == currentId))
    report = reportResult.scalar_one_or_none()
    chain.append(LongitudinalEntry(
      scanId=scan.id,
      createdAt=scan.createdAt,
      noduleCount=report.noduleCount if report else len(nodulesList),
      overallRiskScore=report.overallRiskScore if report else None,
      nodules=[
        NoduleResult(
          id=n.id,
          bboxX1=n.bboxX1, bboxY1=n.bboxY1, bboxZ1=n.bboxZ1,
          bboxX2=n.bboxX2, bboxY2=n.bboxY2, bboxZ2=n.bboxZ2,
          centerXMm=n.centerXMm, centerYMm=n.centerYMm, centerZMm=n.centerZMm,
          diameterMm=n.diameterMm, detectionScore=n.detectionScore,
          riskScore=n.riskScore, riskLabel=n.riskLabel,
          growthRateMmPerMonth=n.growthRateMmPerMonth,
          efficientnetLabel=n.efficientnetLabel,
          efficientnetCancer=n.efficientnetCancer,
          efficientnetBenign=n.efficientnetBenign,
          efficientnetInfection=n.efficientnetInfection,
          efficientnetNormal=n.efficientnetNormal,
        ) for n in nodulesList
      ]
    ))
    currentId = scan.linkedScanId
  chain.reverse()
  return chain


@router.get("/{scanId}/all-detected")
async def getAllDetectedImages(
  scanId: UUID,
  user: User = Depends(getCurrentUser),
  db: AsyncSession = Depends(getDb),
):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")

  reportResult = await db.execute(select(Report).where(Report.scanId == scanId))
  report = reportResult.scalar_one_or_none()
  if not report or not report.findingsJson:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report Not Found!")

  findings = report.findingsJson
  allDetected = findings.get("allDetectedImages", [])
  if not allDetected:
    return {"scanId": str(scanId), "totalDetectedSlices": 0, "images": []}

  images = []
  for item in allDetected:
    try:
      url = await storageService.getSignedUrl(item["storagePath"])
    except Exception:
      url = None
    images.append({
      "sliceIdx": item["sliceIdx"],
      "filename": item.get("filename", ""),
      "noduleCount": item["noduleCount"],
      "maxCancerProb": item["maxCancerProb"],
      "imageUrl": url,
    })

  images.sort(key=lambda x: x["maxCancerProb"], reverse=True)

  return {
    "scanId": str(scanId),
    "totalDetectedSlices": len(images),
    "images": images,
  }
