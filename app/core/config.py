"""
Centralized application configuration.

All values are sourced from environment variables (see .env.example). Using
pydantic-settings means required variables are validated at startup rather
than failing with confusing errors deep inside the app.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/project_management"

    # JWT
    JWT_SECRET_KEY: str = "insecure-dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # Misc
    SEED_DEMO_DATA: bool = True
    PROJECT_NAME: str = "Project Management API"


settings = Settings()
