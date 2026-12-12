from contextlib import asynccontextmanager
import json
from pathlib import Path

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
        from sqlalchemy.orm import Session
        rules_path = Path(__file__).parent / "risk" / "rules.json"
        rules = json.loads(rules_path.read_text(encoding="utf-8"))
        with Session(engine) as db:
            if db.query(contracts.Rule).count() == 0:
                for rule in rules:
                    db.add(contracts.Rule(id=rule["id"], category=rule["category"], patterns=rule["patterns"], condition=rule.get("condition"), weight=rule["weight"], explanation=rule["explanation"], recommendation=rule["recommendation"]))
                db.commit()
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
    classifier = "tfidf-logreg" if settings.CLASSIFIER_MODE in {"tfidf", "tfidf-logreg"} else settings.CLASSIFIER_MODE
    return {"status": "ok", "classifier": classifier}
