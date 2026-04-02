from schemas.patientSchema import PatientCreate, PatientUpdate, PatientResponse
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from models.patientModel import Patient
from models.reportModel import Report
from api.deps import getCurrentUser
from sqlalchemy import select, desc
from models.userModel import User
from models.scanModel import Scan
from core.database import getDb
from typing import List
from uuid import UUID
router = APIRouter(prefix="/patients", tags=["Patients"])
@router.post("/", response_model=PatientResponse)
async def createPatient(patientData: PatientCreate, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  existingResult = await db.execute(select(Patient).where(
    (Patient.userId == user.id) & 
    ((Patient.mrn == patientData.mrn) | (Patient.nationalId == patientData.nationalId))
  ))
  if existingResult.scalar_one_or_none():
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Patient With This MRN/National ID Already Exists!")
  patient = Patient(**patientData.dict(), userId=user.id)
  db.add(patient)
  await db.commit()
  await db.refresh(patient)
  return patient
@router.get("/", response_model=List[PatientResponse])
async def listPatients(user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Patient).where(Patient.userId == user.id).order_by(desc(Patient.createdAt)))
  patients = result.scalars().all()
  response = []
  for p in patients:
    lastScanResult = await db.execute(select(Scan).where(Scan.patientId == p.id).order_by(desc(Scan.createdAt)).limit(1))
    lastScan = lastScanResult.scalar_one_or_none()
    highestRisk = None
    if lastScan:
      reportResult = await db.execute(select(Report).where(Report.scanId == lastScan.id))
      report = reportResult.scalar_one_or_none()
      highestRisk = report.highestRiskLabel if report else None
    p_resp = PatientResponse.from_orm(p)
    p_resp.lastScanDate = lastScan.createdAt if lastScan else None
    p_resp.highestRiskLabel = highestRisk
    response.append(p_resp)
  return response
@router.get("/{patientId}", response_model=PatientResponse)
async def getPatient(patientId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Patient).where(Patient.id == patientId, Patient.userId == user.id))
  patient = result.scalar_one_or_none()
  if not patient:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient Not Found!")
  lastScanResult = await db.execute(select(Scan).where(Scan.patientId == patient.id).order_by(desc(Scan.createdAt)).limit(1))
  lastScan = lastScanResult.scalar_one_or_none()
  highestRisk = None
  if lastScan:
    reportResult = await db.execute(select(Report).where(Report.scanId == lastScan.id))
    report = reportResult.scalar_one_or_none()
    highestRisk = report.highestRiskLabel if report else None
  p_resp = PatientResponse.from_orm(patient)
  p_resp.lastScanDate = lastScan.createdAt if lastScan else None
  p_resp.highestRiskLabel = highestRisk
  return p_resp
@router.put("/{patientId}", response_model=PatientResponse)
async def updatePatient(patientId: UUID, updateData: PatientUpdate, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Patient).where(Patient.id == patientId, Patient.userId == user.id))
  patient = result.scalar_one_or_none()
  if not patient:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient Not Found!")
  for key, value in updateData.dict(exclude_unset=True).items():
    setattr(patient, key, value)
  await db.commit()
  await db.refresh(patient)
  return patient
@router.delete("/{patientId}")
async def deletePatient(patientId: UUID, user: User = Depends(getCurrentUser), db: AsyncSession = Depends(getDb)):
  result = await db.execute(select(Patient).where(Patient.id == patientId, Patient.userId == user.id))
  patient = result.scalar_one_or_none()
  if not patient:
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient Not Found!")
  await db.delete(patient)
  await db.commit()
  return {"detail": "Patient Deleted!"}