from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://finance:finance@localhost:5432/finance"
    jwt_secret: str = "dev-secret-change-me-solo-para-desarrollo-local"
    cors_origins: str = "http://localhost:5173"  # separadas por coma

    access_token_minutes: int = 30
    refresh_token_days: int = 30

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
