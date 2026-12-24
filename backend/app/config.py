from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Twiggy Genie"
    environment: str = "development"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 1440
    database_url: str = (
        "mssql+pyodbc://@localhost\\SQLEXPRESS/python_connection"
        "?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes"
        "&TrustServerCertificate=yes"
        )
    cors_origins: str = "http://localhost:5173"
    api_base_url: str = "http://127.0.0.1:8000"
    delivery_speed_kmph: float = 25.0
    max_auto_order_rupees: float = 2000.0
    confirmation_ttl_minutes: int = 10
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
