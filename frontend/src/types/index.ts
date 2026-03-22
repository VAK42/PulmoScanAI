export interface User {
  id: number;
  email: string;
  fullName: string;
  role: string;
  createdAt: string;
}
export interface Scan {
  id: string;
  userId: number;
  originalFilename: string;
  fileFormat: string;
  status: string;
  errorMessage: string | null;
  patientAge: number | null;
  patientGender: string | null;
  smokingHistory: boolean | null;
  smokingYears: number | null;
  familyHistory: boolean | null;
  createdAt: string;
}
export interface ScanSummary {
  scanId: string;
  originalFilename: string;
  createdAt: string;
  status: string;
  noduleCount: number | null;
  highestRiskLabel: string | null;
}
export interface NoduleResult {
  id: number;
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
}
export interface ScanResult {
  scanId: string;
  status: string;
  noduleCount: number;
  lungRadsCategory: string | null;
  highestRiskLabel: string | null;
  overallRiskScore: number | null;
  findings: string[] | null;
  doctorAdvice: string | null;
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