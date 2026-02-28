"""Application configuration using Pydantic settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Model Configuration
    MODEL_PATH: str = "models/gesture_recognizer.task"

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    # WebSocket Configuration
    WS_MAX_SIZE: int = 10 * 1024 * 1024  # 10MB
    WS_TIMEOUT: int = 60  # seconds

    # Performance
    MAX_CONCURRENT_STREAMS: int = 10
    FRAME_SKIP: int = 0  # 0=process all frames, 1=skip 1 frame

    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
