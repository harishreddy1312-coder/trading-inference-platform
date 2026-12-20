from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    redis_url: str = "memory://"  # standalone default; set redis://... to use Redis
    model_path: str = "services/inference_api/app/models/model.joblib"
    cache_ttl_seconds: int = 2
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
