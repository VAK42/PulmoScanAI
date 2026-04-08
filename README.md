<!-- Terminal 1 — Redis -->
bashredis-server --daemonize yes
redis-cli ping
<!-- Terminal 2 — Celery -->
bash
cd /media/truong/01DBB45ECE0C4E00/dl/PulmoScanAI/backend
conda activate pulmoscan
celery -A tasks.celeryApp worker --loglevel=info
<!-- Terminal 3 — Backend -->
bash
cd /media/truong/01DBB45ECE0C4E00/dl/PulmoScanAI/backend
conda activate pulmoscan
sudo fuser -k 8000/tcp 2>/dev/null
uvicorn main:app --reload --host 0.0.0.0 --port 8000
<!-- Terminal 4 — Frontend -->
bash
cd /media/truong/01DBB45ECE0C4E00/dl/PulmoScanAI/frontend
npm run dev
<!-- Kiểm tra: -->

http://localhost:8000 → {"Service":"PulmoScanAI API","Status":"Running"}
http://localhost:3000 → Giao diện web