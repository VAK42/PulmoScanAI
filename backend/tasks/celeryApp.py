import warnings
warnings.filterwarnings("ignore", message=".*cuda.cudart.*", category=FutureWarning)
from celery.signals import worker_ready
from core.config import settings
from celery import Celery
celeryApp = Celery("pulmo", broker=settings.redis_url, backend=settings.redis_url, include=["tasks.inferenceTask", "tasks.subscriptionTasks"])
celeryApp.conf.update(
  task_serializer="json",
  accept_content=["json"],
  result_serializer="json",
  timezone="UTC",
  enable_utc=True,
  task_track_started=True,
  worker_hijack_root_logger=False,
  beat_schedule={
    "resetDailyScans": {
      "task": "tasks.inferenceTask.resetDailyScans",
      "schedule": 86400.0
    },
    "checkExpiredSubscriptions": {
      "task": "tasks.subscriptionTasks.checkExpiredSubscriptions",
      "schedule": 86400.0
    }
  }
)
@worker_ready.connect
def preloadModel(sender, **kwargs):
  from services.inferenceService import loadModel, loadEfficientNet, loadYOLO
  import logging
  logging.getLogger(__name__).info("Pre-loading ML Models At Worker Startup...")
  loadModel()
  loadEfficientNet()
  loadYOLO()
  logging.getLogger(__name__).info("All ML Models Pre-loaded Successfully!")