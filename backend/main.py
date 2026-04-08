from api.routes import authRouter, scanRouter, userRouter, adminRouter, paymentRouter, planRouter, patientRouter
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from fastapi.responses import JSONResponse
from core.config import settings
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="PulmoScanAI", version="1.0.0", description="Lung Cancer Detector")
app.state.limiter = limiter

app.add_middleware(
  CORSMiddleware,
  allow_origins=[settings.frontend_url],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

app.include_router(authRouter.router)
app.include_router(scanRouter.router)
app.include_router(userRouter.router)
app.include_router(planRouter.router)
app.include_router(adminRouter.router)
app.include_router(paymentRouter.router)
app.include_router(patientRouter.router)


@app.exception_handler(RateLimitExceeded)
async def rateLimitHandler(request: Request, exc: RateLimitExceeded):
  return JSONResponse(status_code=429, content={"detail": "Rate Limit Exceeded"})

@app.exception_handler(HTTPException)
async def httpExceptionHandler(request: Request, exc: HTTPException):
  return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail.title()})

@app.exception_handler(Exception)
async def generalExceptionHandler(request: Request, exc: Exception):
  return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


@app.on_event("startup")
async def startup():
  # try:
  #   from services.inferenceService import loadModel, loadEfficientNet, loadYOLO
  #   loadModel()
  #   loadEfficientNet()
  #   loadYOLO()
  # except Exception as e:
  # print(f"Startup Model Loading Error: {e}")
  print(f"Startup Model Loading Error:")


@app.get("/")
async def root():
  return {"Service": "PulmoScanAI API", "Status": "Running"}

@app.get("/health")
async def health():
  return {"Status": "Healthy"}
