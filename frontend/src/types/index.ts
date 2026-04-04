export interface User {
  id: string;
  email: string;
  fullName: string;
  role: string;
  subscriptionPlan?: string;
  features?: string[];
  createdAt: string;
}
export interface Scan {
  id: string;
  userId: string;
  originalFilename: string;
  fileFormat: string;
  status: string;
  errorMessage: string | null;
  patientAge: number | null;
  patientGender: string | null;
  smokingHistory: boolean | null;
  smokingYears: number | null;
  familyHistory: boolean | null;
  volumeDepth: number | null;
  volumeHeight: number | null;
  volumeWidth: number | null;
  createdAt: string;
}
export interface ScanSummary {
  scanId: string;
  originalFilename: string;
  createdAt: string;
  status: string;
  noduleCount: number | null;
  highestRiskLabel: string | null;
  patientName: string | null;
}
export interface NoduleResult {
  id: string;
  bboxX1: number;
  bboxY1: number;
  bboxZ1: number;
  bboxX2: number;
  bboxY2: number;
  bboxZ2: number;
  centerXMm: number;
  centerYMm: number;
  centerZMm: number;
  diameterMm: number;
  detectionScore: number;
  riskScore: number | null;
  riskLabel: string | null;
  growthRateMmPerMonth: number | null;
  efficientnetLabel: string | null;
  efficientnetCancer: number | null;
  efficientnetBenign: number | null;
  efficientnetInfection: number | null;
  efficientnetNormal: number | null;
  gradCamUrlAxial: string | null;
  gradCamUrlCoronal: string | null;
  gradCamUrlSagittal: string | null;
  rawPatchUrl: string | null;
  gradCamVolumeUrl: string | null;
  isotropicSpacing: number;
}
export interface Nodule3D {
  center_vox: [number, number, number];
  center_world: [number, number, number];
  diameter_mm: number;
  det_score: number;
  risk_score: number;
  risk_label: string;
}
export interface ScanResult {
  scanId: string;
  status: string;
  createdAt: string;
  patientName: string | null;
  noduleCount: number;
  linkedScanId: string | null;
  lungRadsCategory: string | null;
  highestRiskLabel: string | null;
  overallRiskScore: number | null;
  findings: any | null;
  doctorAdvice: string | null;
  volumeDepth: number | null;
  volumeHeight: number | null;
  volumeWidth: number | null;
  objMeshUrl: string | null;
  nodulesJson3d: Nodule3D[] | null;
  patientMeta?: {
    age: number;
    gender: string;
    smokingHistory: boolean;
    smokingYears: number;
    familyHistory: boolean;
  };
  nodules: NoduleResult[];
}
export interface UsageInfo {
  scansUsedToday: number;
  scansUsedThisMonth: number;
  dailyLimit: number;
  monthlyLimit: number;
}
export interface AdminStats {
  totalUsers: number;
  totalScans: number;
}
export interface TokenResponse {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
}
export interface Plan {
  planId: string;
  nameEn: string;
  nameVi: string;
  priceVnd: number;
  dailyScanLimit: number;
  features: string[];
  sortOrder: number;
  isDefault: boolean;
  isActive: boolean;
}