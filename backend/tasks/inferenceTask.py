import SimpleITK as sitk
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

topSlices2D = 5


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


def resolveTargetPath(extractDir, allFiles):
  extensions = {os.path.splitext(f)[1].lower() for f in allFiles}
  if extensions & {".dcm", ".mhd"}:
    return extractDir, False
  if extensions & {".png", ".jpg", ".jpeg"}:
    return extractDir, True
  return extractDir, False


def collect2dFilesFromDir(dirPath):
  supported = {".dcm", ".mhd", ".png", ".jpg", ".jpeg"}
  files = []
  for f in sorted(os.listdir(dirPath)):
    if f.startswith("."):
      continue
    if os.path.splitext(f)[1].lower() in supported:
      files.append(os.path.join(dirPath, f))
  return files


def loadMhdVolume(path):
  img = sitk.ReadImage(path)
  volumeNumpy = sitk.GetArrayFromImage(img).astype(np.float32)
  spacing = np.array(img.GetSpacing()[::-1], dtype=np.float64)
  origin = np.array(img.GetOrigin()[::-1], dtype=np.float64)
  return volumeNumpy, spacing, origin


def load2dSliceFromDcm(path):
  ds = pydicom.dcmread(path)
  rawPixel = ds.pixel_array.astype(np.float32)
  slope = float(getattr(ds, "RescaleSlope", 1))
  intercept = float(getattr(ds, "RescaleIntercept", 0))
  huArray = rawPixel * slope + intercept
  huMin, huMax = -1200, 600
  sliceU8 = ((np.clip(huArray, huMin, huMax) - huMin) / (huMax - huMin) * 255).astype(np.uint8)
  pixelSpacing = 1.0
  if hasattr(ds, "PixelSpacing"):
    try:
      pixelSpacing = float(ds.PixelSpacing[0])
    except Exception:
      pass
  origH, origW = rawPixel.shape[:2]
  return sliceU8, pixelSpacing, origW


def load2dSliceFromMhd(path):
  img = sitk.ReadImage(path)
  arr = sitk.GetArrayFromImage(img)
  sliceArr = arr[0] if arr.ndim == 3 else arr
  sliceArr = sliceArr.astype(np.float32)
  sliceU8 = ((sliceArr - sliceArr.min()) / (sliceArr.max() - sliceArr.min() + 1e-6) * 255).astype(np.uint8)
  spacing = img.GetSpacing()
  pixelSpacing = float(spacing[0]) if spacing else 1.0
  origW = sliceU8.shape[1]
  return sliceU8, pixelSpacing, origW


def load2dSliceFromImage(path):
  rawPixel = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
  if rawPixel is None:
    raise ValueError(f"Failed To Read Image: {path}")
  rawPixel = rawPixel.astype(np.float32)
  sliceU8 = ((rawPixel - rawPixel.min()) / (rawPixel.max() - rawPixel.min() + 1e-6) * 255).astype(np.uint8)
  pixelSpacing = 1.0
  origW = sliceU8.shape[1]
  return sliceU8, pixelSpacing, origW


def loadSlice2d(path):
  ext = os.path.splitext(path)[1].lower()
  if ext == ".dcm":
    return load2dSliceFromDcm(path)
  if ext == ".mhd":
    return load2dSliceFromMhd(path)
  return load2dSliceFromImage(path)


def prepare2dInput(sliceU8, origW):
  slice512 = cv2.resize(sliceU8, (512, 512))
  sliceRgb512 = np.stack([slice512, slice512, slice512], axis=-1)
  scaleToOrig = origW / 512
  return slice512, sliceRgb512, scaleToOrig


async def run2dPipelineOnSlice(sliceRgb512, scaleToOrig, pixelSpacing, scanId, noduleIndexOffset):
  yoloDetections = inferenceService.runYOLODetection(sliceRgb512)
  results = []
  localIdx = 0

  sliceSuffix = f"_off{noduleIndexOffset}"
  yoloSliceDetectionPath = None
  if yoloDetections:
    yoloSliceDetectionPath = await gradCamService.saveYoloDetectionImage(
      sliceRgb512, yoloDetections, scanId, suffix=sliceSuffix
    )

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

    globalIdx = noduleIndexOffset + localIdx

    gradCamPath = await gradCamService.saveGradCam2D(gradCam2d, patch224, scanId, suffix=f"_n{globalIdx}")
    originalPath = await gradCamService.saveOriginalSlice2D(patch224, scanId, suffix=f"_n{globalIdx}")
    yoloCropPath = await gradCamService.saveYoloNoduleCrop(
      sliceRgb512, det["bbox2d"], scanId, noduleIdx=globalIdx
    )

    riskLabel = "malignant" if efficientnetResult["label"] == "cancer" else "benign"

    results.append({
      "riskScore": efficientnetResult["probabilities"]["cancer"],
      "riskLabel": riskLabel,
      "diameterMm": float(diameterMm),
      "detectionScore": det["detectionScore"],
      "efficientnetLabel": efficientnetResult["label"],
      "efficientnetCancer": efficientnetResult["probabilities"]["cancer"],
      "efficientnetBenign": efficientnetResult["probabilities"]["benign"],
      "efficientnetInfection": efficientnetResult["probabilities"]["infection"],
      "efficientnetNormal": efficientnetResult["probabilities"]["normal"],
      "bbox2d": det["bbox2d"],
      "cx": cx,
      "cy": cy,
      "gradCamPath": gradCamPath,
      "originalPath": originalPath,
      "yoloCropPath": yoloCropPath,
      "yoloSliceDetectionPath": yoloSliceDetectionPath,
    })
    localIdx += 1
  return results


async def buildFullSliceGradCam(sliceRgb512, scanId, nodules, suffix=""):
  import numpy as np
  import cv2
  import torch
  device = next(inferenceService.efficientnetInstance.parameters()).device
  mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
  gradCamFull = np.zeros((512, 512), dtype=np.float32)
  if nodules:
    for n in nodules:
      x1, y1, x2, y2 = n["bbox2d"]
      pad = 32
      px1, py1 = max(0, int(x1-pad)), max(0, int(y1-pad))
      px2, py2 = min(512, int(x2+pad)), min(512, int(y2+pad))
      patch = sliceRgb512[py1:py2, px1:px2]
      if patch.size == 0:
        continue
      pw, ph = px2 - px1, py2 - py1
      patch224 = cv2.resize(patch, (224, 224))
      imgNorm = (patch224.astype(np.float32) / 255.0 - mean) / mean
      tensor = torch.from_numpy(imgNorm.transpose(2, 0, 1)).float().unsqueeze(0).to(device)
      predIdx = list(inferenceService.efficientnetLabels.values()).index(n["efficientnetLabel"])
      patchHeatmap = gradCamService.generateGradCam(inferenceService.efficientnetInstance, tensor, targetClass=predIdx)
      patchHeatmapResized = cv2.resize(patchHeatmap, (pw, ph))
      gradCamFull[py1:py2, px1:px2] = np.maximum(gradCamFull[py1:py2, px1:px2], patchHeatmapResized)
  gradCamPathFull = await gradCamService.saveGradCam2D(gradCamFull, sliceRgb512, scanId, suffix=suffix)
  originalPathFull = await gradCamService.saveOriginalSlice2D(sliceRgb512, scanId, suffix=suffix)
  structuralPath = await gradCamService.saveStructuralHighlight2D(sliceRgb512, scanId, suffix=suffix)
  circledPath, circleCount = await gradCamService.saveCircledNodules2D(
    gradCamFull, sliceRgb512, scanId, threshold=settings.cls_score_threshold, suffix=suffix
  )
  return gradCamPathFull, originalPathFull, structuralPath, circledPath


# ================================================================
# MỚI: Lưu ảnh detection vào folder "all_detected" cho bác sĩ xem
# ================================================================

async def saveAllDetectedSlice(sliceRgb512, detections, scanId, sliceIdx):
  """
  Lưu 1 ảnh slice (đã vẽ bbox YOLO) vào folder all_detected/{scanId}/
  để bác sĩ có thể xem lại toàn bộ ảnh có nốt.
  Trả về storage path.
  """
  import cv2
  img = sliceRgb512.copy()
  for det in detections:
    x1, y1, x2, y2 = [int(v) for v in det["bbox2d"]]
    score = det.get("detectionScore", 0.0)
    cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 255), 1)
    label = f"{score:.2f}"
    cv2.putText(img, label, (x1, max(y1 - 4, 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)

  tmpDir = tempfile.mkdtemp()
  filename = f"slice_{sliceIdx:04d}.jpg"
  localPath = os.path.join(tmpDir, filename)
  cv2.imwrite(localPath, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
  storagePath = f"all_detected/{scanId}/{filename}"
  await storageService.uploadFile(localPath, storagePath)
  os.remove(localPath)
  os.rmdir(tmpDir)
  return storagePath


@celeryApp.task(name="tasks.inferenceTask.inferScan", bind=True, max_retries=2)
def inferScan(self, scanId: str):
  try:
    runAsync(inferScanAsync(scanId))
  except Exception as exc:
    runAsync(markFailed(scanId, str(exc)))
    raise


async def inferScanAsync(scanId: str):
  async with AsyncSessionLocal() as db:
    result   = await db.execute(select(Scan).where(Scan.id == scanId))
    scan     = result.scalar_one_or_none()
    if not scan:
      return

    userResult = await db.execute(
      select(User).options(selectinload(User.plan)).where(User.id == scan.userId)
    )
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
      # ── Download file ──
      signedUrl = await storageService.getSignedUrl(scan.storagePath)
      localPath = os.path.join(tmpDir, scan.originalFilename)
      async with httpx.AsyncClient() as client:
        async with client.stream("GET", signedUrl, timeout=300) as resp:
          with open(localPath, "wb") as f:
            async for chunk in resp.aiter_bytes():
              f.write(chunk)

      import zipfile
      targetPath = localPath
      is2dZip = False
      if localPath.lower().endswith(".zip"):
        extractDir = os.path.join(tmpDir, "extracted")
        os.makedirs(extractDir, exist_ok=True)
        with zipfile.ZipFile(localPath, "r") as zipRef:
          zipRef.extractall(extractDir)
        os.remove(localPath)
        allFiles = [f for f in os.listdir(extractDir) if not f.startswith(".")]
        resolvedDir, resolvedIs2d = resolveTargetPath(extractDir, allFiles)
        targetPath = resolvedDir
        is2dZip = resolvedIs2d

      if scan.diagnosticType == "2d" and os.path.isdir(targetPath):
        is2dZip = True

      isDir = os.path.isdir(targetPath)
      ext = os.path.splitext(targetPath)[1].lower() if not isDir else ""
      isMhd = ext == ".mhd"
      isDcm = ext == ".dcm"
      isNativeImage = ext in {".png", ".jpg", ".jpeg"}
      isMhd3d = False
      if isMhd:
        img = sitk.ReadImage(targetPath)
        isMhd3d = sitk.GetArrayFromImage(img).ndim == 3 and sitk.GetArrayFromImage(img).shape[0] > 1

      is3dDir = isDir and not is2dZip

      # ==============================================================
      # PIPELINE 3D — CT Volume (.zip → folder DICOM / .mhd 3D)
      # ==============================================================
      if (is3dDir or isMhd3d) and scan.diagnosticType != "2d":
        print(f"Executing 3D Volumetric DICOM Diagnostic Pipeline For Scan: {scanId}")
        if isMhd3d:
          volumeNumpy, spacing, origin = loadMhdVolume(targetPath)
        else:
          volumeNumpy, spacing, origin = preprocessService.loadVolume(targetPath)

        preprocessed = preprocessService.preprocessVolume(volumeNumpy, spacing)
        detections, dims = inferenceService.runDetection(preprocessed)

        scan.volumeDepth  = dims["depth"]
        scan.volumeHeight = dims["height"]
        scan.volumeWidth  = dims["width"]
        detections.sort(key=lambda d: d["detectionScore"], reverse=True)

        nodules = []
        for det in detections:
          bbox   = det["bbox"]
          patch  = preprocessService.cropPatch(preprocessed, bbox)
          riskScore, riskLabel = inferenceService.runClassifier(patch)

          centerVoxX = (bbox[0]+bbox[3])/2 if len(bbox)>=6 else bbox[0]
          centerVoxY = (bbox[1]+bbox[4])/2 if len(bbox)>=6 else bbox[1]
          centerVoxZ = (bbox[2]+bbox[5])/2 if len(bbox)>=6 else bbox[2]
          centerVox  = np.array([centerVoxX, centerVoxY, centerVoxZ], dtype=np.float64)
          centerWorld = preprocessService.voxelToWorld(centerVox, origin, spacing)
          diameterMm  = 0.0
          if len(bbox) >= 6:
            diameterMm = max(bbox[3]-bbox[0], bbox[4]-bbox[1], bbox[5]-bbox[2]) * spacing[0]

          patchTensor     = torch.from_numpy(patch).float().unsqueeze(0).unsqueeze(0)
          gradCamVolume   = gradCamService.generateGradCam(inferenceService.classifierInstance, patchTensor)
          axialPath       = await gradCamService.saveGradCamSlices(gradCamVolume, "axial",    scanId, len(nodules), baseSlice=patch)
          coronalPath     = await gradCamService.saveGradCamSlices(gradCamVolume, "coronal",  scanId, len(nodules), baseSlice=patch)
          sagittalPath    = await gradCamService.saveGradCamSlices(gradCamVolume, "sagittal", scanId, len(nodules), baseSlice=patch)
          rawPatch        = preprocessService.cropPatch(volumeNumpy, bbox)
          rawPatchPath    = await gradCamService.saveBinaryVolume(rawPatch,      scanId, len(nodules), folder="raw")
          volumetricGradCamPath = await gradCamService.saveBinaryVolume(gradCamVolume, scanId, len(nodules), folder="gradcam")

          efficientnetResult = None
          if efficientnetEnabled:
            axialSlice         = preprocessService.extractAxialSlice(preprocessed, bbox)
            efficientnetResult = inferenceService.runEfficientNet(axialSlice)

          noduleRecord = Nodule(
            scanId=scanId,
            bboxX1=bbox[0] if len(bbox)>=6 else 0, bboxY1=bbox[1] if len(bbox)>=6 else 0,
            bboxZ1=bbox[2] if len(bbox)>=6 else 0, bboxX2=bbox[3] if len(bbox)>=6 else 0,
            bboxY2=bbox[4] if len(bbox)>=6 else 0, bboxZ2=bbox[5] if len(bbox)>=6 else 0,
            centerXMm=float(centerWorld[0]), centerYMm=float(centerWorld[1]), centerZMm=float(centerWorld[2]),
            diameterMm=float(diameterMm), detectionScore=det["detectionScore"],
            riskScore=riskScore, riskLabel=riskLabel,
            gradCamAxialPath=axialPath, gradCamCoronalPath=coronalPath, gradCamSagittalPath=sagittalPath,
            rawPatchPath=rawPatchPath, gradCamVolumePath=volumetricGradCamPath,
            isotropicSpacing=float(spacing[0]),
            efficientnetLabel    =efficientnetResult["label"] if efficientnetResult else None,
            efficientnetCancer   =efficientnetResult["probabilities"]["cancer"]    if efficientnetResult else None,
            efficientnetBenign   =efficientnetResult["probabilities"]["benign"]    if efficientnetResult else None,
            efficientnetInfection=efficientnetResult["probabilities"]["infection"] if efficientnetResult else None,
            efficientnetNormal   =efficientnetResult["probabilities"]["normal"]    if efficientnetResult else None,
          )
          db.add(noduleRecord)
          nodules.append({
            "riskScore": riskScore, "riskLabel": riskLabel,
            "diameterMm": float(diameterMm), "detectionScore": det["detectionScore"],
            "efficientnetLabel":  efficientnetResult["label"] if efficientnetResult else None,
            "efficientnetCancer": efficientnetResult["probabilities"]["cancer"] if efficientnetResult else None,
          })

        await db.flush()

        # Longitudinal growth rate
        if scan.linkedScanId:
          priorResult = await db.execute(select(Scan).where(Scan.id == scan.linkedScanId))
          priorScan   = priorResult.scalar_one_or_none()
          if priorScan and priorScan.processingFinishedAt and scan.processingStartedAt:
            monthsDelta = max((scan.processingStartedAt - priorScan.processingFinishedAt).days / 30.44, 0.1)
            priorNodules = (await db.execute(select(Nodule).where(Nodule.scanId == priorScan.id))).scalars().all()
            allCurrentNodules = (await db.execute(select(Nodule).where(Nodule.scanId == scanId))).scalars().all()
            for currentNodule in allCurrentNodules:
              if not priorNodules:
                break
              currentCenter = np.array([currentNodule.centerXMm, currentNodule.centerYMm, currentNodule.centerZMm])
              priorCenter   = np.array([[p.centerXMm, p.centerYMm, p.centerZMm] for p in priorNodules])
              dists         = np.linalg.norm(priorCenter - currentCenter, axis=1)
              closestIdx    = int(np.argmin(dists))
              if dists[closestIdx] < 20.0:
                priorDiam = priorNodules[closestIdx].diameterMm or 0.0
                currentNodule.growthRateMmPerMonth = (currentNodule.diameterMm - priorDiam) / monthsDelta
        await db.flush()

        findings = reportService.generateFindings(nodules)
        doctorAdvice = reportService.generateDoctorAdvice(nodules, patientMeta)
        overallRisk  = max((n["riskScore"] for n in nodules), default=0.0)
        highestLabel = "malignant" if any(n["riskLabel"] == "malignant" for n in nodules) else "benign"
        lungRads = reportService.getLungRadsCategory(
          max((n["diameterMm"] for n in nodules), default=0.0), overallRisk
        ) if nodules else "1"

        reportRecord = Report(
          scanId=scanId, overallRiskScore=overallRisk, noduleCount=len(nodules),
          highestRiskLabel=highestLabel if nodules else None,
          findingsJson=findings, doctorAdvice=doctorAdvice, lungRadsCategory=lungRads,
        )
        db.add(reportRecord)
        await db.flush()

        scanResultDict = {
          "scanId": scanId, "patientName": patient.fullName if patient else "N/A",
          "noduleCount": len(nodules), "highestRiskLabel": highestLabel if nodules else None,
          "overallRiskScore": overallRisk, "findings": findings,
          "doctorAdvice": doctorAdvice, "patientMeta": patientMeta,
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
        cleanPath       = await reportService.generatePdf(scanResultDict, watermark=False)
        reportRecord.pdfPathWatermarked = watermarkedPath
        reportRecord.pdfPathClean       = cleanPath
        scan.status               = "done"
        scan.processingFinishedAt = datetime.now(timezone.utc)
        await db.commit()

      # ==============================================================
      # PIPELINE 2D — Nhiều slice (zip 2D / dcm đơn / mhd / image)
      # ==============================================================
      elif is2dZip or isDcm or isMhd or isNativeImage:
        print(f"Executing 2D Pipeline (YOLOv8 + EfficientNet) For Scan: {scanId}")
        sliceFiles = collect2dFilesFromDir(targetPath) if is2dZip else [targetPath]
        if is2dZip:
          print(f"2D Zip: {len(sliceFiles)} Slice(s) Found")

        perSliceResults = []
        globalNoduleIdx = 0

        for sliceIdx, slicePath in enumerate(sliceFiles):
          try:
            sliceU8, pixelSpacing, origW = loadSlice2d(slicePath)
          except Exception as eLoad:
            print(f"Skipping Slice {sliceIdx} ({os.path.basename(slicePath)}): {eLoad}")
            continue

          slice512, sliceRgb512, scaleToOrig = prepare2dInput(sliceU8, origW)
          sliceNodules = await run2dPipelineOnSlice(sliceRgb512, scaleToOrig, pixelSpacing, scanId, globalNoduleIdx)
          globalNoduleIdx += len(sliceNodules)

          if sliceNodules:
            perSliceResults.append({
              "sliceIdx": sliceIdx,
              "slicePath": slicePath,
              "sliceRgb512": sliceRgb512,
              "pixelSpacing": pixelSpacing,
              "scaleToOrig": scaleToOrig,
              "nodules": sliceNodules,
            })
          print(f"Slice {sliceIdx + 1}/{len(sliceFiles)}: {len(sliceNodules)} Nodule(s) Detected")

        # ──────────────────────────────────────────────────────────
        # MỚI: Lưu TẤT CẢ ảnh có nốt vào folder all_detected
        #       (bác sĩ dùng để xem lại toàn bộ)
        # ──────────────────────────────────────────────────────────
        allDetectedPaths = []
        for sliceEntry in perSliceResults:
          detPath = await saveAllDetectedSlice(
            sliceEntry["sliceRgb512"],
            sliceEntry["nodules"],
            scanId,
            sliceEntry["sliceIdx"],
          )
          allDetectedPaths.append({
            "sliceIdx": sliceEntry["sliceIdx"],
            "storagePath": detPath,
            "noduleCount": len(sliceEntry["nodules"]),
            "maxCancerProb": max(n["efficientnetCancer"] for n in sliceEntry["nodules"]),
            "filename": os.path.basename(sliceEntry["slicePath"]),
          })
        print(f"Saved {len(allDetectedPaths)} Detected Slice(s) To all_detected/{scanId}/")

        # ──────────────────────────────────────────────────────────
        # MỚI: Chọn top 5 slice có tỷ lệ cancer CAO NHẤT
        #       (thay vì top 5 theo số lượng nodule như cũ)
        # ──────────────────────────────────────────────────────────
        if is2dZip and len(perSliceResults) > topSlices2D:
          # Sắp xếp theo max cancer probability giảm dần
          perSliceResults.sort(
            key=lambda s: max(n["efficientnetCancer"] for n in s["nodules"]),
            reverse=True,
          )
          topSliceEntries = perSliceResults[:topSlices2D]
          # Sắp xếp lại theo thứ tự slice gốc để hiển thị
          topSliceEntries.sort(key=lambda s: s["sliceIdx"])
          print(f"Top {topSlices2D} Slices Selected By Highest Cancer Probability")
        else:
          topSliceEntries = perSliceResults

        # ──────────────────────────────────────────────────────────
        # Phần còn lại giữ nguyên logic cũ, chỉ dùng topSliceEntries
        # thay vì perSliceResults
        # ──────────────────────────────────────────────────────────
        nodules = []
        noduleRecords = []
        for sliceEntry in topSliceEntries:
          scaleToOrig = sliceEntry["scaleToOrig"]
          pixelSpacing = sliceEntry["pixelSpacing"]
          sliceIdx = sliceEntry["sliceIdx"]
          for nod in sliceEntry["nodules"]:
            x1, y1, x2, y2 = nod["bbox2d"]
            noduleRecord = Nodule(
              scanId=scanId,
              bboxX1=x1, bboxY1=y1, bboxZ1=0,
              bboxX2=x2, bboxY2=y2, bboxZ2=0,
              centerXMm=float(nod["cx"] * scaleToOrig * pixelSpacing),
              centerYMm=float(nod["cy"] * scaleToOrig * pixelSpacing),
              centerZMm=float(sliceIdx),
              diameterMm=nod["diameterMm"],
              detectionScore=nod["detectionScore"],
              riskScore=nod["riskScore"],
              riskLabel=nod["riskLabel"],
              efficientnetLabel=nod["efficientnetLabel"],
              efficientnetCancer=nod["efficientnetCancer"],
              efficientnetBenign=nod["efficientnetBenign"],
              efficientnetInfection=nod["efficientnetInfection"],
              efficientnetNormal=nod["efficientnetNormal"],
              yoloDetectionPath=nod.get("yoloCropPath"),
            )
            db.add(noduleRecord)
            noduleRecords.append(noduleRecord)
            nodules.append(nod)

        if not nodules:
          overallRisk = 0.0
          highestLabel = "normal"
          findingsJson = {
            "is2D": True, "isZip": is2dZip,
            "noduleCount": 0, "nodules": [], "topSlices": [],
            "allDetectedImages": allDetectedPaths,
            "totalDetectedSlices": len(allDetectedPaths),
          }
          doctorAdvice = reportService.generateDoctorAdvice([], patientMeta)
        else:
          topSlicesSummary = []
          for sliceEntry in topSliceEntries:
            sliceSuffix = f"_s{sliceEntry['sliceIdx']}"
            gradCamPathFull, originalPathFull, structuralPath, circledPath = await buildFullSliceGradCam(
              sliceEntry["sliceRgb512"], scanId, sliceEntry["nodules"], suffix=sliceSuffix
            )
            topSlicesSummary.append({
              "sliceIdx": sliceEntry["sliceIdx"],
              "noduleCount": len(sliceEntry["nodules"]),
              "nodules": sliceEntry["nodules"],
              "gradCamPath": gradCamPathFull,
              "originalPath": originalPathFull,
              "structuralPath": structuralPath,
              "circledPath": circledPath,
              "yoloDetectionPath": sliceEntry["nodules"][0].get("yoloSliceDetectionPath"),
              "probabilities": {
                "cancer": sliceEntry["nodules"][0]["efficientnetCancer"],
                "benign": 1.0 - sliceEntry["nodules"][0]["efficientnetCancer"],
                "infection": 0.0,
                "normal": 0.0,
              },
            })

          overallRisk = max((n["riskScore"] for n in nodules), default=0.0)
          highestLabel = "malignant" if any(n["riskLabel"] == "malignant" for n in nodules) else "benign"
          doctorAdvice = reportService.generateDoctorAdvice(nodules, patientMeta)
          findingsJson = {
            "is2D": True,
            "isZip": is2dZip,
            "totalSlicesScanned": len(sliceFiles),
            "topSlicesSelected": len(topSliceEntries),
            "yoloDetected": len(nodules),
            "nodules": nodules,
            "topSlices": topSlicesSummary,
            "gradCamPath": topSlicesSummary[0]["gradCamPath"] if topSlicesSummary else None,
            "originalPath": topSlicesSummary[0]["originalPath"] if topSlicesSummary else None,
            "structuralPath": topSlicesSummary[0]["structuralPath"] if topSlicesSummary else None,
            "circledPath": topSlicesSummary[0]["circledPath"] if topSlicesSummary else None,
            "yoloDetectionPath": topSlicesSummary[0]["yoloDetectionPath"] if topSlicesSummary else None,
            "probabilities": topSlicesSummary[0]["probabilities"] if topSlicesSummary else {},
            # ── MỚI: Toàn bộ ảnh có nốt (cho bác sĩ xem lại) ──
            "allDetectedImages": allDetectedPaths,
            "totalDetectedSlices": len(allDetectedPaths),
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
        raise ValueError("Unsupported Diagnostic Data Structure - Accepted: dcm, mhd, png, jpg, jpeg, zip!")

    finally:
      import shutil
      if os.path.exists(tmpDir):
        shutil.rmtree(tmpDir, ignore_errors=True)


async def markFailed(scanId: str, errorMessage: str):
  async with AsyncSessionLocal() as db:
    result = await db.execute(select(Scan).where(Scan.id == scanId))
    scan   = result.scalar_one_or_none()
    if scan:
      scan.status               = "failed"
      scan.errorMessage         = errorMessage
      scan.processingFinishedAt = datetime.now(timezone.utc)
      await db.commit()


@celeryApp.task(name="tasks.inferenceTask.resetDailyScans")
def resetDailyScans():
  runAsync(resetDailyScansAsync())


async def resetDailyScansAsync():
  async with AsyncSessionLocal() as db:
    await db.execute(update(User).values(scansUsedToday=0))
    await db.commit()