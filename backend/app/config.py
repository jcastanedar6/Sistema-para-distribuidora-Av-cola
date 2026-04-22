from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    SQLSERVER_DSN: str
    MYSQL_HOST: str
    MYSQL_USER: str
    MYSQL_PASSWORD: str
    MYSQL_DB: str = "pollo_mayoreo"
    POSTGRES_DSN: str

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
