CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE TABLE IF NOT EXISTS "users" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "email" VARCHAR(255) UNIQUE NOT NULL,
  "passwordHash" VARCHAR(255) NOT NULL,
  "fullName" VARCHAR(100) NOT NULL,
  "role" VARCHAR(20) DEFAULT 'user',
  "subscriptionPlan" VARCHAR(20),
  "scansUsedToday" INTEGER DEFAULT 0,
  "scansUsedThisMonth" INTEGER DEFAULT 0,
  "subscriptionExpiresAt" TIMESTAMP WITH TIME ZONE,
  "lastScanResetDate" DATE,
  "apiKey" VARCHAR(64) UNIQUE,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS "patients" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "userId" UUID NOT NULL,
  "mrn" VARCHAR(50) NOT NULL,
  "nationalId" VARCHAR(50) NOT NULL,
  "fullName" VARCHAR(255) NOT NULL,
  "dateOfBirth" DATE NOT NULL,
  "gender" VARCHAR(20) NOT NULL,
  "smokingHistory" BOOLEAN NOT NULL DEFAULT FALSE,
  "smokingYears" INTEGER NOT NULL DEFAULT 0,
  "familyHistory" BOOLEAN NOT NULL DEFAULT FALSE,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("userId") REFERENCES "users" ("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "scans" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "userId" UUID NOT NULL,
  "patientId" UUID NOT NULL,
  "originalFilename" VARCHAR(255),
  "fileFormat" VARCHAR(20),
  "storagePath" VARCHAR(500),
  "status" VARCHAR(20) DEFAULT 'pending',
  "linkedScanId" UUID,
  "errorMessage" TEXT,
  "processingStartedAt" TIMESTAMP WITH TIME ZONE,
  "processingFinishedAt" TIMESTAMP WITH TIME ZONE,
  "volumeDepth" INTEGER,
  "volumeHeight" INTEGER,
  "volumeWidth" INTEGER,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("userId") REFERENCES "users" ("id") ON DELETE CASCADE,
  FOREIGN KEY ("patientId") REFERENCES "patients" ("id") ON DELETE CASCADE,
  FOREIGN KEY ("linkedScanId") REFERENCES "scans" ("id") ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS "reports" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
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
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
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
  "growthRateMmPerMonth" DOUBLE PRECISION,
  "gradCamAxialPath" VARCHAR(500),
  "gradCamCoronalPath" VARCHAR(500),
  "gradCamSagittalPath" VARCHAR(500),
  "efficientnetLabel" VARCHAR(20),
  "efficientnetCancer" DOUBLE PRECISION,
  "efficientnetBenign" DOUBLE PRECISION,
  "efficientnetInfection" DOUBLE PRECISION,
  "efficientnetNormal" DOUBLE PRECISION,
  "rawPatchPath" VARCHAR(500),
  "gradCamVolumePath" VARCHAR(500),
  "isotropicSpacing" DOUBLE PRECISION DEFAULT 1.0,
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("scanId") REFERENCES "scans" ("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "transactions" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "orderCode" BIGINT UNIQUE NOT NULL,
  "userId" UUID NOT NULL,
  "plan" VARCHAR(20) NOT NULL,
  "status" VARCHAR(20) DEFAULT 'pending',
  "createdAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY ("userId") REFERENCES "users" ("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "plans" (
  "id" UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  "planId" VARCHAR(20) UNIQUE NOT NULL,
  "nameEn" VARCHAR(100) NOT NULL,
  "nameVi" VARCHAR(100) NOT NULL,
  "priceVnd" INTEGER NOT NULL DEFAULT 0,
  "dailyScanLimit" INTEGER NOT NULL DEFAULT 2,
  "features" JSONB DEFAULT '[]',
  "sortOrder" INTEGER DEFAULT 0,
  "isDefault" BOOLEAN DEFAULT FALSE,
  "isActive" BOOLEAN NOT NULL DEFAULT TRUE,
  "updatedAt" TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO "plans" ("planId","nameEn","nameVi","priceVnd","dailyScanLimit","features","sortOrder","isDefault") VALUES
  ('basic','Basic','Cơ Bản',0,2,'[]',0,TRUE),
  ('pro','Pro','Chuyên Nghiệp',2000,999999,'["advancedViz","cleanPdf"]',1,FALSE),
  ('ultra','Ultra','Siêu Cấp',2500,999999,'["advancedViz","2dAnalysis","cleanPdf","priorityQueue"]',2,FALSE),
  ('enterprise','Enterprise','Doanh Nghiệp',-1,999999,'["advancedViz","2dAnalysis","cleanPdf","priorityQueue"]',3,FALSE);