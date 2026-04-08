#!/bin/bash
celery -A tasks.celeryApp worker --loglevel=info --concurrency=2 &
uvicorn main:app --host 0.0.0.0 --port 7860