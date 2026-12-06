from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "KagazMitra AI"
    API_V1_PREFIX: str = "/api/v1"
    GEMINI_API_KEY: str = " "
    GEMINI_MODEL: str = " "
    MAX_FILE_SIZE_MB: int = 15
    ALLOWED_ORIGINS: list[str] = ["*"]

    class Config:
        env_file = ".env"


settings = Settings()
