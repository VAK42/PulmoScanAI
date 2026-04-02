import numpy as np
import tempfile
import pydicom
import asyncio
import httpx
import torch
import cv2
import os
from services import preprocessService, inferenceService, gradCamService, reportService, storageService
from core.database import AsyncSessionLocal
from datetime import datetime, timezone
from models.patientModel import Patient
from sqlalchemy.orm import selectinload
from tasks.celeryApp import celeryApp
from sqlalchemy import select, update
from models.noduleModel import Nodule
from models.reportModel import Report
from models.userModel import User
from models.scanModel import Scan
from core.config import settings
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
    userResult = await db.execute(select(User).options(selectinload(User.plan)).where(User.id == scan.userId))
    scanUser = userResult.scalar_one_or_none()
    userPlan = scanUser.plan if scanUser else None
    features = userPlan.features if userPlan else []
    efficientnetEnabled = "2dAnalysis" in (features or [])
    scan.status = "processing"
    scan.processingStartedAt = datetime.now(timezone.utc)
    await db.commit()
    tmpDir = tempfile.mkdtemp()
    try:
      signedUrl = await storageService.getSignedUrl(scan.storagePath)
      localPath = os.path.join(tmpDir, scan.originalFilename)
      async with httpx.AsyncClient() as client:
        async with client.stream("GET", signedUrl, timeout=300) as resp:
          with open(localPath, "wb") as f:
            async for chunk in resp.aiter_bytes():
              f.write(chunk)
      import zipfile
      if localPath.lower().endswith(".zip"):
        extractDir = os.path.join(tmpDir, "extracted")
        os.makedirs(extractDir, exist_ok=True)
        with zipfile.ZipFile(localPath, "r") as zipRef:
          zipRef.extractall(extractDir)
        os.remove(localPath)
        targetPath = extractDir
      else:
        targetPath = localPath
      isDir = os.path.isdir(targetPath)
      if isDir:
        print(f"Executing 3D Volumetric DICOM Diagnostic Pipeline For Scan: {scanId}")
        volumeNumpy, spacing, origin = preprocessService.loadVolume(targetPath)
        preprocessed = preprocessService.preprocessVolume(volumeNumpy, spacing)
        detections, dims = inferenceService.runDetection(preprocessed)
        scan.volumeDepth = dims["depth"]
        scan.volumeHeight = dims["height"]
        scan.volumeWidth = dims["width"]
        detections.sort(key=lambda d: d["detectionScore"], reverse=True)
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
          axialPath = await gradCamService.saveGradCamSlices(gradCamVolume, "axial", scanId, len(nodules), baseSlice=patch)
          coronalPath = await gradCamService.saveGradCamSlices(gradCamVolume, "coronal", scanId, len(nodules), baseSlice=patch)
          sagittalPath = await gradCamService.saveGradCamSlices(gradCamVolume, "sagittal", scanId, len(nodules), baseSlice=patch)
          rawPatch = preprocessService.cropPatch(volumeNumpy, bbox)
          rawPatchPath = await gradCamService.saveBinaryVolume(rawPatch, scanId, len(nodules), folder="raw")
          volumetricGradCamPath = await gradCamService.saveBinaryVolume(gradCamVolume, scanId, len(nodules), folder="gradcam")
          efficientnetResult = None
          if efficientnetEnabled:
            axialSlice = preprocessService.extractAxialSlice(preprocessed, bbox)
            efficientnetResult = inferenceService.runEfficientNet(axialSlice)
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
            gradCamSagittalPath=sagittalPath,
            rawPatchPath=rawPatchPath,
            gradCamVolumePath=volumetricGradCamPath,
            isotropicSpacing=float(spacing[0]),
            efficientnetLabel=efficientnetResult["label"] if efficientnetResult else None,
            efficientnetCancer=efficientnetResult["probabilities"]["cancer"] if efficientnetResult else None,
            efficientnetBenign=efficientnetResult["probabilities"]["benign"] if efficientnetResult else None,
            efficientnetInfection=efficientnetResult["probabilities"]["infection"] if efficientnetResult else None,
            efficientnetNormal=efficientnetResult["probabilities"]["normal"] if efficientnetResult else None,
          )
          db.add(noduleRecord)
          nodules.append({
            "riskScore": riskScore,
            "riskLabel": riskLabel,
            "diameterMm": float(diameterMm),
            "detectionScore": det["detectionScore"],
            "efficientnetLabel": efficientnetResult["label"] if efficientnetResult else None,
            "efficientnetCancer": efficientnetResult["probabilities"]["cancer"] if efficientnetResult else None,
          })
        await db.flush()
        if scan.linkedScanId:
          priorResult = await db.execute(select(Scan).where(Scan.id == scan.linkedScanId))
          priorScan = priorResult.scalar_one_or_none()
          if priorScan and priorScan.processingFinishedAt and scan.processingStartedAt:
            monthsDelta = max((scan.processingStartedAt - priorScan.processingFinishedAt).days / 30.44, 0.1)
            priorNodulesResult = await db.execute(select(Nodule).where(Nodule.scanId == priorScan.id))
            priorNodules = priorNodulesResult.scalars().all()
            allCurrentNodules = (await db.execute(select(Nodule).where(Nodule.scanId == scanId))).scalars().all()
            for currentNodule in allCurrentNodules:
              if not priorNodules:
                break
              currentCenter = np.array([currentNodule.centerXMm, currentNodule.centerYMm, currentNodule.centerZMm])
              priorCenter = np.array([[p.centerXMm, p.centerYMm, p.centerZMm] for p in priorNodules])
              dists = np.linalg.norm(priorCenter - currentCenter, axis=1)
              closestIdx = int(np.argmin(dists))
              if dists[closestIdx] < 20.0:
                priorDiam = priorNodules[closestIdx].diameterMm or 0.0
                currentNodule.growthRateMmPerMonth = (currentNodule.diameterMm - priorDiam) / monthsDelta
        await db.flush()
        findings = reportService.generateFindings(nodules)
        patientRes = await db.execute(select(Patient).where(Patient.id == scan.patientId))
        patient = patientRes.scalar_one_or_none()
        patientMeta = {
          "age": (datetime.now(timezone.utc).year - patient.dateOfBirth.year) if patient else 0,
          "gender": patient.gender if patient else "Unknown",
          "smokingHistory": patient.smokingHistory if patient else False,
          "smokingYears": patient.smokingYears if patient else 0,
          "familyHistory": patient.familyHistory if patient else False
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
          "patientName": patient.fullName if patient else "N/A",
          "noduleCount": len(nodules),
          "highestRiskLabel": highestLabel if nodules else None,
          "overallRiskScore": overallRisk,
          "findings": findings,
          "doctorAdvice": doctorAdvice,
          "patientMeta": patientMeta
        }
        watermarkedPath = await reportService.generatePdf(scanResultDict, watermark=True)
        cleanPath = await reportService.generatePdf(scanResultDict, watermark=False)
        reportRecord.pdfPathWatermarked = watermarkedPath
        reportRecord.pdfPathClean = cleanPath
        scan.status = "done"
        scan.processingFinishedAt = datetime.now(timezone.utc)
        await db.commit()
      elif targetPath.lower().endswith(".dcm"):
        print(f"Executing 2D Single-Slice DICOM Diagnostic Pipeline For Scan: {scanId}")
        ds = pydicom.dcmread(targetPath)
        sliceData = ds.pixel_array.astype(np.float32)
        clipped = np.clip(sliceData, -1000, 400)
        normalized = (clipped - (-1000)) / (400 - (-1000))
        sliceU8 = (np.clip(normalized, 0.0, 1.0) * 255).astype(np.uint8)
        sliceResized = cv2.resize(sliceU8, (224, 224), interpolation=cv2.INTER_LINEAR)
        sliceRgb = np.stack([sliceResized, sliceResized, sliceResized], axis=-1)
        efficientnetResult = inferenceService.runEfficientNet(sliceRgb)
        predIdx = list(inferenceService.efficientnetLabels.values()).index(efficientnetResult["label"])
        device = next(inferenceService.efficientnetInstance.parameters()).device
        mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        std = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        imgF = sliceRgb.astype(np.float32) / 255.0
        imgNorm = (imgF - mean) / std
        tensor = torch.from_numpy(imgNorm.transpose(2, 0, 1)).float().unsqueeze(0).to(device)
        gradCam2d = gradCamService.generateGradCam(inferenceService.efficientnetInstance, tensor, targetClass=predIdx)
        gradCamPath = runAsync(gradCamService.saveGradCam2D(gradCam2d, sliceRgb, scanId))
        originalPath = runAsync(gradCamService.saveOriginalSlice2D(sliceRgb, scanId))
        structuralPath = runAsync(gradCamService.saveStructuralHighlight2D(sliceRgb, scanId))
        circledPath, circleCount = runAsync(gradCamService.saveCircledNodules2D(gradCam2d, sliceRgb, scanId, threshold=settings.cls_score_threshold))
        doctorAdvice = "Analysis Generated Via Comprehensive 2D EfficientNet Screening - Routine Follow-up Recommended!"
        if efficientnetResult["probabilities"]["cancer"] > settings.cls_score_threshold:
          doctorAdvice = "High Risk Detected Via 2D Classifier - Immediate Referral To A Pulmonologist Is Strongly Recommended!"
        reportRecord = Report(
          scanId=scanId,
          overallRiskScore=efficientnetResult["probabilities"]["cancer"],
          noduleCount=circleCount,
          highestRiskLabel=efficientnetResult["label"],
          findingsJson={"is2D": True, "probabilities": {**efficientnetResult["probabilities"], "gradCamPath": gradCamPath, "originalPath": originalPath, "structuralPath": structuralPath, "circledPath": circledPath}, "gradCamPath": gradCamPath},
          doctorAdvice=doctorAdvice
        )
        db.add(reportRecord)
        await db.flush()
        patientRes = await db.execute(select(Patient).where(Patient.id == scan.patientId))
        patient = patientRes.scalar_one_or_none()
        patientMeta = {
          "age": (datetime.now(timezone.utc).year - patient.dateOfBirth.year) if patient else 0,
          "gender": patient.gender if patient else "Unknown",
          "smokingHistory": patient.smokingHistory if patient else False,
          "smokingYears": patient.smokingYears if patient else 0,
          "familyHistory": patient.familyHistory if patient else False
        }
        scanResultDict = {
          "scanId": scanId,
          "patientName": patient.fullName if patient else "N/A",
          "noduleCount": circleCount,
          "highestRiskLabel": efficientnetResult["label"],
          "overallRiskScore": efficientnetResult["probabilities"]["cancer"],
          "findings": {"is2D": True, "probabilities": {**efficientnetResult["probabilities"], "gradCamPath": gradCamPath, "originalPath": originalPath, "structuralPath": structuralPath, "circledPath": circledPath}, "gradCamPath": gradCamPath},
          "doctorAdvice": doctorAdvice,
          "patientMeta": patientMeta
        }
        watermarkedPath = await reportService.generatePdf(scanResultDict, watermark=True)
        cleanPath = await reportService.generatePdf(scanResultDict, watermark=False)
        reportRecord.pdfPathWatermarked = watermarkedPath
        reportRecord.pdfPathClean = cleanPath
        scan.status = "done"
        scan.processingFinishedAt = datetime.now(timezone.utc)
        await db.commit()
      else:
        raise ValueError("Unsupported Diagnostic Data Structure - Pure DICOM Only!")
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