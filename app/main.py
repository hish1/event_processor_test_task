import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router as api_router
from app.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

@asynccontextmanager
async def lifespan(app: FastAPI):

    start_scheduler()

    try:
        yield
    finally:
        stop_scheduler()


app = FastAPI(
    lifespan=lifespan
)

app.include_router(api_router, prefix="/api", tags=["API"])
