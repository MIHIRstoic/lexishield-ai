from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import Settings
from app.core.database import Base, engine
from app.models import contracts  # noqa: F401

settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.get("/", summary="API root")
def root():
    """Return basic service information."""
    return {"name": settings.PROJECT_NAME, "status": "ok"}


@app.get("/health", summary="Health check")
def health():
    """Report service health and the configured classifier."""
    return {"status": "ok", "classifier": settings.CLASSIFIER_MODE}
