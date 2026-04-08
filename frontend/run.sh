#!/bin/bash
# =============================================================
# run.sh — Chạy PulmoScanAI (backend Docker + frontend local)
# Chạy từ thư mục gốc PulmoScanAI/
# =============================================================

set -e
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

echo -e "${GREEN}=== PulmoScanAI — Start ===${NC}"

# ── Bước 0: Kiểm tra vị trí ──
if [ ! -f "compose.yml" ]; then
  echo -e "${RED}Lỗi: Hãy chạy script này từ thư mục PulmoScanAI/ (chứa compose.yml)${NC}"
  exit 1
fi

# ── Bước 1: Copy các file đã fix vào backend ──
echo -e "\n${YELLOW}[1/5] Copy các file đã fix conflict...${NC}"

FIXED_DIR="fixed_files"  # thư mục chứa các file từ Claude

copy_if_exists() {
  local src="$FIXED_DIR/backend/$1"
  local dst="backend/$1"
  if [ -f "$src" ]; then
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    echo "  ✓ $dst"
  fi
}

copy_if_exists ".env"
copy_if_exists "main.py"
copy_if_exists "requirements.txt"
copy_if_exists "core/config.py"
copy_if_exists "models/noduleModel.py"
copy_if_exists "schemas/scanSchema.py"
copy_if_exists "services/gradCamService.py"
copy_if_exists "tasks/inferenceTask.py"
copy_if_exists "api/routes/scanRouter.py"

# ── Bước 2: Tạo .env frontend ──
echo -e "\n${YELLOW}[2/5] Tạo frontend/.env.local...${NC}"
cat > frontend/.env.local << 'EOF'
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_CONTACT_EMAIL=vutrandangkhoa7@gmail.com
EOF
echo "  ✓ frontend/.env.local → trỏ vào localhost:8000"

# ── Bước 3: Build và chạy Docker backend ──
echo -e "\n${YELLOW}[3/5] Build & start Docker (redis + api + worker)...${NC}"
docker compose down --remove-orphans 2>/dev/null || true
docker compose build --no-cache
docker compose up -d

echo -e "  ✓ Containers đang chạy:"
docker compose ps

# ── Bước 4: Migration DB ──
echo -e "\n${YELLOW}[4/5] Chạy migration DB (thêm cột yoloDetectionPath)...${NC}"
echo "  Chờ API khởi động..."
sleep 8

docker compose exec api python - << 'PYEOF'
import asyncio
from core.database import AsyncSessionLocal
from sqlalchemy import text

async def migrate():
    async with AsyncSessionLocal() as db:
        try:
            await db.execute(text('ALTER TABLE nodules ADD COLUMN IF NOT EXISTS "yoloDetectionPath" VARCHAR(500)'))
            await db.commit()
            print("  ✓ Migration OK: cột yoloDetectionPath đã được thêm")
        except Exception as e:
            print(f"  ⚠ Migration: {e}")

asyncio.run(migrate())
PYEOF

# ── Bước 5: Chạy frontend ──
echo -e "\n${YELLOW}[5/5] Cài dependencies và start frontend...${NC}"
cd frontend

if [ ! -d "node_modules" ]; then
  echo "  Cài npm packages..."
  npm install
fi

echo -e "\n${GREEN}=== Tất cả đã sẵn sàng! ===${NC}"
echo ""
echo "  Backend API : http://localhost:8000"
echo "  API Docs    : http://localhost:8000/docs"
echo "  Frontend    : http://localhost:3000 (đang khởi động...)"
echo ""
echo "  Logs backend: docker compose logs -f api"
echo "  Logs worker : docker compose logs -f worker"
echo ""

npm run dev
