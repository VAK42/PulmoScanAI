CREATE TABLE IF NOT EXISTS "users" (
  "id" SERIAL PRIMARY KEY,
  "email" VARCHAR(255) UNIQUE NOT NULL,
  "passwordHash" VARCHAR(255) NOT NULL,
  "fullName" VARCHAR(100) NOT NULL,
  "role" VARCHAR(20) DEFAULT 'user',
  "subscriptionPlan" VARCHAR(20) DEFAULT 'basic',
  "scansUsedToday" INTEGER DEFAULT 0,
  "scansUsedThisMonth" INTEGER DEFAULT 0,
  "lastScanResetDate" DATE,
  "apiKey" VARCHAR(64) UNIQUE,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE TABLE IF NOT EXISTS "scans" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "userId" INTEGER NOT NULL,
  "originalFilename" VARCHAR(255),
  "fileFormat" VARCHAR(20),
  "storagePath" VARCHAR(500),
  "status" VARCHAR(20) DEFAULT 'pending',
  "errorMessage" TEXT,
  "patientAge" INTEGER,
  "patientGender" VARCHAR(10),
  "smokingHistory" BOOLEAN,
  "smokingYears" INTEGER,
  "familyHistory" BOOLEAN,
  "processingStartedAt" TIMESTAMP WITH TIME ZONE,
  "processingFinishedAt" TIMESTAMP WITH TIME ZONE,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("userId") REFERENCES "users" ("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "reports" (
  "id" SERIAL PRIMARY KEY,
  "scanId" UUID UNIQUE NOT NULL,
  "overallRiskScore" DOUBLE PRECISION,
  "noduleCount" INTEGER,
  "highestRiskLabel" VARCHAR(20),
  "findingsJson" JSONB,
  "doctorAdvice" TEXT,
  "lungRadsCategory" VARCHAR(10),
  "pdfPathWatermarked" VARCHAR(500),
  "pdfPathClean" VARCHAR(500),
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("scanId") REFERENCES "scans" ("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "nodules" (
  "id" SERIAL PRIMARY KEY,
  "scanId" UUID NOT NULL,
  "bboxX1" DOUBLE PRECISION,
  "bboxY1" DOUBLE PRECISION,
  "bboxZ1" DOUBLE PRECISION,
  "bboxX2" DOUBLE PRECISION,
  "bboxY2" DOUBLE PRECISION,
  "bboxZ2" DOUBLE PRECISION,
  "centerXMm" DOUBLE PRECISION,
  "centerYMm" DOUBLE PRECISION,
  "centerZMm" DOUBLE PRECISION,
  "diameterMm" DOUBLE PRECISION,
  "detectionScore" DOUBLE PRECISION,
  "riskScore" DOUBLE PRECISION,
  "riskLabel" VARCHAR(20),
  "gradCamAxialPath" VARCHAR(500),
  "gradCamCoronalPath" VARCHAR(500),
  "gradCamSagittalPath" VARCHAR(500),
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("scanId") REFERENCES "scans" ("id") ON DELETE CASCADE
);