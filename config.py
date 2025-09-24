import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database Configuration
    database_url: str = "sqlite:///./crop_disease_tracker.db"
    
    # JWT Configuration
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Weather API
    openweather_api_key: Optional[str] = None
    
    # Application Settings
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # File Upload Settings
    max_file_size: int = 10485760  # 10MB
    upload_dir: str = "uploads"
    
    # AI Model Settings
    model_path: str = "models/plant_disease_model.pth"
    confidence_threshold: float = 0.7
    
    class Config:
        env_file = ".env"

settings = Settings()
