from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SQLSERVER_DSN: str
    NEON_URL: str
    MONGO_URL: str
    MONGO_DB: str = "pollo_mayoreo"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str
    SMTP_PASSWORD: str

    JWT_SECRET: str
    JWT_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_DAYS: int = 7

    class Config:
        env_file = ".env"


settings = Settings()
