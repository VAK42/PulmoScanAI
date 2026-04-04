import numpy as np
import tempfile
import pydicom
import asyncio
import httpx
import torch
import cv2
import os
from services import preprocessService, inferenceService, gradCamService, reportService, storageService, viewer3dService
from sqlalchemy.orm import selectinload, joinedload
from core.database import AsyncSessionLocal
from datetime import datetime, timezone
from models.patientModel import Patient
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
    patientRes = await db.execute(select(Patient).where(Patient.id == scan.patientId))
    patient = patientRes.scalar_one_or_none()
    patientMeta = {
      "age": (datetime.now(timezone.utc).year - patient.dateOfBirth.year) if patient and patient.dateOfBirth else 0,
      "gender": patient.gender if patient else "Unknown",
      "smokingHistory": patient.smokingHistory if patient else False,
      "smokingYears": patient.smokingYears if patient else 0,
      "familyHistory": patient.familyHistory if patient else False,
    }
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
            priorNodules = (await db.execute(select(Nodule).where(Nodule.scanId == priorScan.id))).scalars().all()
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
        doctorAdvice = reportService.generateDoctorAdvice(nodules, patientMeta)
        overallRisk = max((n["riskScore"] for n in nodules), default=0.0)
        highestLabel = "malignant" if any(n["riskLabel"] == "malignant" for n in nodules) else "benign"
        lungRads = reportService.getLungRadsCategory(
          max((n["diameterMm"] for n in nodules), default=0.0), overallRisk
        ) if nodules else "1"
        reportRecord = Report(
          scanId=scanId,
          overallRiskScore=overallRisk,
          noduleCount=len(nodules),
          highestRiskLabel=highestLabel if nodules else None,
          findingsJson=findings,
          doctorAdvice=doctorAdvice,
          lungRadsCategory=lungRads,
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
          "patientMeta": patientMeta,
        }
        try:
          nodulesForViewer = []
          for det, nod in zip(detections, nodules):
            bbox = det["bbox"]
            cVox = [(bbox[0]+bbox[3])/2, (bbox[1]+bbox[4])/2, (bbox[2]+bbox[5])/2]
            nodulesForViewer.append({
              "center_vox": cVox,
              "center_world": [round(float(preprocessService.voxelToWorld(np.array(cVox), origin, spacing)[i]), 1) for i in range(3)],
              "diameter_mm": round(nod["diameterMm"], 2),
              "det_score": round(det["detectionScore"], 4),
              "risk_score": round(nod["riskScore"], 4),
              "risk_label": nod["riskLabel"],
            })
          vertsXyz, faces, _ = viewer3dService.generateLungMesh(preprocessed, step_size=4)
          objContent = viewer3dService.buildObjString(vertsXyz, faces)
          objPath = await viewer3dService.saveObjMesh(objContent, scanId)
          reportRecord.objMeshPath = objPath
          reportRecord.nodulesJson3d = nodulesForViewer
        except Exception as e3d:
          print(f"3D Mesh Generation Failed (Non-Critical): {e3d}")
        watermarkedPath = await reportService.generatePdf(scanResultDict, watermark=True)
        cleanPath = await reportService.generatePdf(scanResultDict, watermark=False)
        reportRecord.pdfPathWatermarked = watermarkedPath
        reportRecord.pdfPathClean = cleanPath
        scan.status = "done"
        scan.processingFinishedAt = datetime.now(timezone.utc)
        await db.commit()
      elif targetPath.lower().endswith(".dcm"):
        print(f"Executing 2D Pipeline (YOLOv8 + EfficientNet) For Scan: {scanId}")
        ds = pydicom.dcmread(targetPath)
        rawPixel = ds.pixel_array.astype(np.float32)
        slope = float(getattr(ds, "RescaleSlope", 1))
        intercept = float(getattr(ds, "RescaleIntercept", 0))
        huArray = rawPixel * slope + intercept
        huMin, huMax = -1200, 600
        sliceU8 = ((np.clip(huArray, huMin, huMax) - huMin) / (huMax - huMin) * 255).astype(np.uint8)
        slice512 = cv2.resize(sliceU8, (512, 512))
        sliceRgb512 = np.stack([slice512, slice512, slice512], axis=-1)
        pixelSpacing = 1.0
        if hasattr(ds, "PixelSpacing"):
          try:
            pixelSpacing = float(ds.PixelSpacing[0])
          except Exception:
            pass
        origH, origW = rawPixel.shape[:2]
        scaleToOrig = origW / 512
        yoloDetections = inferenceService.runYOLODetection(sliceRgb512)
        print(f"YOLOv8: {len(yoloDetections)} Nodule(s) Detected")
        nodules = []
        noduleRecords = []
        for det in yoloDetections:
          x1, y1, x2, y2 = det["bbox2d"]
          cx, cy = det["cx"], det["cy"]
          pad = 10
          H, W = sliceRgb512.shape[:2]
          px1 = max(0, x1 - pad)
          py1 = max(0, y1 - pad)
          px2 = min(W, x2 + pad)
          py2 = min(H, y2 + pad)
          patch = sliceRgb512[py1:py2, px1:px2]
          if patch.size == 0:
            patch = sliceRgb512
          patch224 = cv2.resize(patch, (224, 224))
          efficientnetResult = inferenceService.runEfficientNet(patch224)
          diameterMm = ((x2 - x1) * scaleToOrig) * pixelSpacing
          predIdx = list(inferenceService.efficientnetLabels.values()).index(efficientnetResult["label"])
          device = next(inferenceService.efficientnetInstance.parameters()).device
          mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
          imgNorm = (patch224.astype(np.float32) / 255.0 - mean) / mean
          tensor = torch.from_numpy(imgNorm.transpose(2, 0, 1)).float().unsqueeze(0).to(device)
          gradCam2d = gradCamService.generateGradCam(inferenceService.efficientnetInstance, tensor, targetClass=predIdx)
          noduleIdx = len(noduleRecords)
          gradCamPath = runAsync(gradCamService.saveGradCam2D(gradCam2d, patch224, scanId, suffix=f"_n{noduleIdx}"))
          originalPath = runAsync(gradCamService.saveOriginalSlice2D(patch224, scanId, suffix=f"_n{noduleIdx}"))
          riskLabel = "malignant" if efficientnetResult["label"] == "cancer" else "benign"
          noduleRecord = Nodule(
            scanId=scanId,
            bboxX1=x1, bboxY1=y1, bboxZ1=0,
            bboxX2=x2, bboxY2=y2, bboxZ2=0,
            centerXMm=float(cx * scaleToOrig * pixelSpacing),
            centerYMm=float(cy * scaleToOrig * pixelSpacing),
            centerZMm=0.0,
            diameterMm=float(diameterMm),
            detectionScore=det["detectionScore"],
            riskScore=efficientnetResult["probabilities"]["cancer"],
            riskLabel=riskLabel,
            efficientnetLabel=efficientnetResult["label"],
            efficientnetCancer=efficientnetResult["probabilities"]["cancer"],
            efficientnetBenign=efficientnetResult["probabilities"]["benign"],
            efficientnetInfection=efficientnetResult["probabilities"]["infection"],
            efficientnetNormal=efficientnetResult["probabilities"]["normal"],
          )
          db.add(noduleRecord)
          noduleRecords.append(noduleRecord)
          nodules.append({
            "riskScore": efficientnetResult["probabilities"]["cancer"],
            "riskLabel": riskLabel,
            "diameterMm": float(diameterMm),
            "detectionScore": det["detectionScore"],
            "efficientnetLabel": efficientnetResult["label"],
            "efficientnetCancer": efficientnetResult["probabilities"]["cancer"],
            "bbox2d": det["bbox2d"],
            "gradCamPath": gradCamPath,
            "originalPath": originalPath,
          })
        if not nodules:
          overallRisk = 0.0
          highestLabel = "normal"
          findingsJson = {"is2D": False, "noduleCount": 0, "nodules": []}
          doctorAdvice = reportService.generateDoctorAdvice([], patientMeta)
        else:
          mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
          device = next(inferenceService.efficientnetInstance.parameters()).device
          imgNormFull = (sliceRgb512.astype(np.float32) / 255.0 - mean) / mean
          tensorFull = torch.from_numpy(imgNormFull.transpose(2, 0, 1)).float().unsqueeze(0).to(device)
          gradCamFull = gradCamService.generateGradCam(inferenceService.efficientnetInstance, tensorFull)
          gradCamPathFull = runAsync(gradCamService.saveGradCam2D(gradCamFull, sliceRgb512, scanId))
          originalPathFull = runAsync(gradCamService.saveOriginalSlice2D(sliceRgb512, scanId))
          structuralPath = runAsync(gradCamService.saveStructuralHighlight2D(sliceRgb512, scanId))
          circledPath, circleCount = runAsync(
            gradCamService.saveCircledNodules2D(gradCamFull, sliceRgb512, scanId, threshold=settings.cls_score_threshold)
          )
          overallRisk = max((n["riskScore"] for n in nodules), default=0.0)
          highestLabel = "malignant" if any(n["riskLabel"] == "malignant" for n in nodules) else "benign"
          topNoduleProbs = {
            "cancer": nodules[0]["efficientnetCancer"],
            "benign": 1.0 - nodules[0]["efficientnetCancer"], 
            "infection": 0.0,
            "normal": 0.0
          }
          doctorAdvice = reportService.generateDoctorAdvice(nodules, patientMeta)
          findingsJson = {
            "is2D": True,
            "yoloDetected": len(nodules),
            "nodules": nodules,
            "gradCamPath": gradCamPathFull,
            "probabilities": {
              "gradCamPath": gradCamPathFull,
              "gradCamUrl": gradCamPathFull,
              "originalPath": originalPathFull,
              "originalUrl": originalPathFull,
              "structuralPath": structuralPath,
              "structuralUrl": structuralPath,
              "circledPath": circledPath,
              "circledUrl": circledPath,
              **topNoduleProbs
            },
          }
        reportRecord = Report(
          scanId=scanId,
          overallRiskScore=overallRisk,
          noduleCount=len(nodules),
          highestRiskLabel=highestLabel.lower(),
          findingsJson=findingsJson,
          doctorAdvice=doctorAdvice,
        )
        db.add(reportRecord)
        await db.flush()
        scanResultDict = {
          "scanId": scanId,
          "patientName": patient.fullName if patient else "N/A",
          "noduleCount": len(nodules),
          "highestRiskLabel": highestLabel.lower(),
          "overallRiskScore": overallRisk,
          "findings": findingsJson,
          "doctorAdvice": doctorAdvice,
          "patientMeta": patientMeta,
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