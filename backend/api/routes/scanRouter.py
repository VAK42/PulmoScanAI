import os
import tempfile
from schemas.scanSchema import UploadResponse, ScanStatusResponse, ScanResult, NoduleResult, ScanSummary
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.responses import RedirectResponse
from tasks.inferenceTask import inferScan
from models.noduleModel import Nodule
from models.reportModel import Report
from services import storageService
from api.deps import getCurrentUser
from models.userModel import User
from models.scanModel import Scan
from core.database import getDb
from sqlalchemy import select
from typing import Optional
from datetime import date
router = APIRouter(prefix="/scan", tags=["Scan"])
@router.post("/upload", response_model=UploadResponse)
async def uploadScan(
  file: UploadFile = File(...),
  patientAge: Optional[int] = Form(None),
  patientGender: Optional[str] = Form(None),
  smokingHistory: Optional[bool] = Form(None),
  smokingYears: Optional[int] = Form(None),
  familyHistory: Optional[bool] = Form(None),
  user: User = Depends(getCurrentUser),
  db: AsyncSession = Depends(getDb)
):
  filename = file.filename or "unknown"
  ext = os.path.splitext(filename)[1].lower()
  if ext != ".dcm":
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported File Format! Only DICOM (.dcm) Files Are Allowed!")
  today = date.today()
  if user.lastScanResetDate != today:
    user.scansUsedToday = 0
    user.lastScanResetDate = today
  planLimits = {
      "basic": 2,
      "pro": 50,
      "ultra": 200,
      "enterprise": 999999
  }
  dailyLimit = planLimits.get(getattr(user, "subscriptionPlan", "basic"), 2)
  if user.scansUsedToday >= dailyLimit:
    raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=f"Daily Limit Reached For {getattr(user, 'subscriptionPlan', 'basic').capitalize()} Plan!")
  fileContent = await file.read()
  if len(fileContent) > 2 * 1024 * 1024:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File Size Exceeds 2MB Limit!")
  tmpDir = tempfile.mkdtemp()
  localPath = os.path.join(tmpDir, filename)
  with open(localPath, "wb") as f:
    f.write(fileContent)
  fileFormat = "dcm"
  storagePath = f"scans/{user.id}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  scan = Scan(
    userId=user.id,
    originalFilename=filename,
    fileFormat=fileFormat,
    storagePath=storagePath,
    patientAge=patientAge,
    patientGender=patientGender,
    smokingHistory=smokingHistory,
    smokingYears=smokingYears,
    familyHistory=familyHistory
  )
  db.add(scan)
  user.scansUsedToday += 1
  user.scansUsedThisMonth += 1
  await db.commit()
  await db.refresh(scan)
  inferScan.delay(str(scan.id))
  return UploadResponse(scanId=str(scan.id), status="pending", estimatedWaitSeconds=60)
@router.get("/{scanId}/status", response_model=ScanStatusResponse)
async def getScanStatus(scanId: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")
  return ScanStatusResponse(scanId=str(scan.id), status=scan.status, errorMessage=scan.errorMessage)
@router.get("/{scanId}/result", response_model=ScanResult)
async def getScanResult(scanId: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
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
      bboxX1=n.bboxX1,
      bboxY1=n.bboxY1,
      bboxZ1=n.bboxZ1,
      bboxX2=n.bboxX2,
      bboxY2=n.bboxY2,
      bboxZ2=n.bboxZ2,
      centerXMm=n.centerXMm,
      centerYMm=n.centerYMm,
      centerZMm=n.centerZMm,
      diameterMm=n.diameterMm,
      detectionScore=n.detectionScore,
      riskScore=n.riskScore,
      riskLabel=n.riskLabel
    )
    for n in nodulesList
  ]
  return ScanResult(
    scanId=str(scan.id),
    status=scan.status,
    noduleCount=len(nodulesList),
    lungRadsCategory=report.lungRadsCategory if report else None,
    highestRiskLabel=report.highestRiskLabel if report else None,
    overallRiskScore=report.overallRiskScore if report else None,
    findings=report.findingsJson if report else None,
    doctorAdvice=report.doctorAdvice if report else None,
    nodules=nodules
  )
@router.get("/{scanId}/gradcam/{noduleId}/{plane}")
async def getGradCam(scanId: str, noduleId: int, plane: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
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
@router.get("/{scanId}/reportPdf")
async def getReportPdf(scanId: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Report).where(Report.scanId == scanId))
  report = result.scalar_one_or_none()
  if not report:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report Not Found!")
  pdfPath = report.pdfPathClean
  if not pdfPath:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF Not Available!")
  signedUrl = await storageService.getReportSignedUrl(pdfPath)
  return RedirectResponse(url=signedUrl)
@router.get("/history", response_model=list[ScanSummary])
async def getScanHistory(page: int = 1, limit: int = 20, search: str = "", sortBy: str = "createdAt", sortOrder: str = "desc", user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  offset = (page - 1) * limit
  query = select(Scan).where(Scan.userId == user.id)
  if search:
    query = query.where(Scan.originalFilename.ilike(f"%{search}%"))
  if sortBy == "createdAt":
    sortAttr = Scan.createdAt
  else:
    sortAttr = Scan.createdAt
  if sortOrder == "desc":
    query = query.order_by(sortAttr.desc())
  else:
    query = query.order_by(sortAttr.asc())
  result = await db.execute(query.offset(offset).limit(limit))
  scans = result.scalars().all()
  summaries = []
  for scan in scans:
    reportResult = await db.execute(select(Report).where(Report.scanId == scan.id))
    report = reportResult.scalar_one_or_none()
    summaries.append(ScanSummary(
      scanId=str(scan.id),
      originalFilename=scan.originalFilename,
      createdAt=scan.createdAt,
      status=scan.status,
      noduleCount=report.noduleCount if report else None,
      highestRiskLabel=report.highestRiskLabel if report else None
    ))
  return summaries
@router.delete("/{scanId}")
async def deleteScan(scanId: str, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Scan).where(Scan.id == scanId, Scan.userId == user.id))
  scan = result.scalar_one_or_none()
  if not scan:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan Not Found!")
  if scan.storagePath:
    await storageService.deleteFile(scan.storagePath)
  await db.delete(scan)
  await db.commit()
  return {"detail": "Scan Deleted!"}