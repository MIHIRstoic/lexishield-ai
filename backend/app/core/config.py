from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "LexiShield AI"
    DATABASE_URL: str = "sqlite:///./lexishield.db"
    CORS_ORIGINS: str | list[str] = "http://localhost:5173"
    CLASSIFIER_MODE: str = "tfidf-logreg"
    CONFIDENCE_THRESHOLD: float = 0.25
    DOMAIN_THRESHOLD: float = 0.35
    MAX_UPLOAD_MB: int = 10
    MAX_PAGES: int = 40
    DEMO_API_KEY: str | None = None
    RATE_LIMIT_UPLOADS: int = 100

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    def cors_origins(self) -> list[str]:
        if isinstance(self.CORS_ORIGINS, list):
            return self.CORS_ORIGINS
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
