from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/clientes"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    environment: str = "development"
    admin_username: str = ""
    admin_password: str = ""
    auth_secret: str = ""
    app_base_url: str = "http://localhost:5173"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True
    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"
    @property
    def auth_is_configured(self) -> bool:
        return all((self.admin_username, self.admin_password, self.auth_secret))
@lru_cache
def get_settings() -> Settings:
    return Settings()
