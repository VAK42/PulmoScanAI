import tempfile
import asyncio
import httpx
import torch
import os
from services import preprocessService, inferenceService, gradCamService, reportService, storageService
from core.database import AsyncSessionLocal
from datetime import datetime, timezone
from sqlalchemy import select, update
from tasks.celeryApp import celeryApp
from models.noduleModel import Nodule
from models.reportModel import Report
from models.userModel import User
from models.scanModel import Scan
def runAsync(coro):
  try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
      import concurrent.futures
      with concurrent.futures.ThreadPoolExecutor() as pool:
        future = pool.submit(asyncio.run, coro)
        return future.result()
    return loop.run_until_complete(coro)
  except RuntimeError:
    return asyncio.run(coro)
@celeryApp.task(name="tasks.inferenceTask.inferScan", bind=True, max_retries=2)
def inferScan(self, scanId: str):
  try:
    runAsync(inferScanAsync(scanId))
  except Exception as exc:
    runAsync(markFailed(scanId, str(exc)))
    raise
async def inferScanAsync(scanId: str):
  async with AsyncSessionLocal() as db:
    result = await db.execute(select(Scan).where(Scan.id == scanId))
    scan = result.scalar_one_or_none()
    if not scan:
      return
    scan.status = "Processing"
    scan.processingStartedAt = datetime.now(timezone.utc)
    await db.commit()
    tmpDir = tempfile.mkdtemp()
    try:
      signedUrl = await storageService.getSignedUrl(scan.storagePath)
      localPath = os.path.join(tmpDir, scan.originalFilename)
      async with httpx.AsyncClient() as client:
        resp = await client.get(signedUrl, timeout=300)
        with open(localPath, "wb") as f:
          f.write(resp.content)
      volumeNumpy, spacing, origin = preprocessService.loadVolume(localPath)
      preprocessed = preprocessService.preprocessVolume(volumeNumpy, spacing)
      detections = inferenceService.runDetection(preprocessed)
      nodules = []
      for det in detections:
        bbox = det["bbox"]
        patch = preprocessService.cropPatch(preprocessed, bbox)
        riskScore, riskLabel = inferenceService.runClassifier(patch)
        centerVoxX = (bbox[0] + bbox[3]) / 2 if len(bbox) >= 6 else bbox[0]
        centerVoxY = (bbox[1] + bbox[4]) / 2 if len(bbox) >= 6 else bbox[1]
        centerVoxZ = (bbox[2] + bbox[5]) / 2 if len(bbox) >= 6 else bbox[2]
        centerVox = np.array([centerVoxX, centerVoxY, centerVoxZ], dtype=np.float64)
        centerWorld = preprocessService.voxelToWorld(centerVox, origin, spacing)
        diameterMm = 0.0
        if len(bbox) >= 6:
          diameterMm = max(bbox[3] - bbox[0], bbox[4] - bbox[1], bbox[5] - bbox[2]) * spacing[0]
        patchTensor = torch.from_numpy(patch).float().unsqueeze(0).unsqueeze(0)
        gradCamVolume = gradCamService.generateGradCam(inferenceService.classifierInstance, patchTensor)
        axialPath = await gradCamService.saveGradCamSlices(gradCamVolume, "axial", scanId, len(nodules))
        coronalPath = await gradCamService.saveGradCamSlices(gradCamVolume, "coronal", scanId, len(nodules))
        sagittalPath = await gradCamService.saveGradCamSlices(gradCamVolume, "sagittal", scanId, len(nodules))
        noduleRecord = Nodule(
          scanId=scanId,
          bboxX1=bbox[0] if len(bbox) >= 6 else 0,
          bboxY1=bbox[1] if len(bbox) >= 6 else 0,
          bboxZ1=bbox[2] if len(bbox) >= 6 else 0,
          bboxX2=bbox[3] if len(bbox) >= 6 else 0,
          bboxY2=bbox[4] if len(bbox) >= 6 else 0,
          bboxZ2=bbox[5] if len(bbox) >= 6 else 0,
          centerXMm=float(centerWorld[0]),
          centerYMm=float(centerWorld[1]),
          centerZMm=float(centerWorld[2]),
          diameterMm=float(diameterMm),
          detectionScore=det["detectionScore"],
          riskScore=riskScore,
          riskLabel=riskLabel,
          gradCamAxialPath=axialPath,
          gradCamCoronalPath=coronalPath,
          gradCamSagittalPath=sagittalPath
        )
        db.add(noduleRecord)
        nodules.append({
          "riskScore": riskScore,
          "riskLabel": riskLabel,
          "diameterMm": float(diameterMm),
          "detectionScore": det["detectionScore"]
        })
      await db.flush()
      findings = reportService.generateFindings(nodules)
      patientMeta = {
        "smokingHistory": scan.smokingHistory,
        "smokingYears": scan.smokingYears,
        "familyHistory": scan.familyHistory
      }
      doctorAdvice = reportService.generateDoctorAdvice(nodules, patientMeta)
      overallRisk = max((n["riskScore"] for n in nodules), default=0.0)
      highestLabel = "malignant" if any(n["riskLabel"] == "malignant" for n in nodules) else "benign"
      lungRads = reportService.getLungRadsCategory(
        max((n["diameterMm"] for n in nodules), default=0.0),
        overallRisk
      ) if nodules else "1"
      reportRecord = Report(
        scanId=scanId,
        overallRiskScore=overallRisk,
        noduleCount=len(nodules),
        highestRiskLabel=highestLabel if nodules else None,
        findingsJson=findings,
        doctorAdvice=doctorAdvice,
        lungRadsCategory=lungRads
      )
      db.add(reportRecord)
      await db.flush()
      scanResultDict = {
        "scanId": scanId,
        "noduleCount": len(nodules),
        "highestRiskLabel": highestLabel if nodules else None,
        "overallRiskScore": overallRisk,
        "findings": findings,
        "doctorAdvice": doctorAdvice
      }
      watermarkedPath = await reportService.generatePdf(scanResultDict, watermark=True)
      cleanPath = await reportService.generatePdf(scanResultDict, watermark=False)
      reportRecord.pdfPathWatermarked = watermarkedPath
      reportRecord.pdfPathClean = cleanPath
      scan.status = "done"
      scan.processingFinishedAt = datetime.now(timezone.utc)
      await db.commit()
    finally:
      import shutil
      if os.path.exists(tmpDir):
        shutil.rmtree(tmpDir, ignore_errors=True)
async def markFailed(scanId: str, errorMessage: str):
  async with AsyncSessionLocal() as db:
    result = await db.execute(select(Scan).where(Scan.id == scanId))
    scan = result.scalar_one_or_none()
    if scan:
      scan.status = "failed"
      scan.errorMessage = errorMessage
      scan.processingFinishedAt = datetime.now(timezone.utc)
      await db.commit()
@celeryApp.task(name="tasks.inferenceTask.resetDailyScans")
def resetDailyScans():
  runAsync(resetDailyScansAsync())
async def resetDailyScansAsync():
  async with AsyncSessionLocal() as db:
    await db.execute(update(User).values(scansUsedToday=0))
    await db.commit()