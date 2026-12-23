from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_name: str = "Instant Photo Share API"
    database_url: str = "sqlite:///./instant_photo_share.db"
    cors_origins: str = "http://localhost:3000"
    default_base_url: str = "http://localhost:3000"
    admin_token: str = ""
    max_upload_bytes: int = 25 * 1024 * 1024

    r2_account_id: str = ""
    r2_access_key_id: str = ""
    r2_secret_access_key: str = ""
    r2_bucket_name: str = ""
    r2_public_base_url: str = ""
    r2_presign_expires: int = 3600

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def storage_is_configured(self) -> bool:
        return all(
            (
                self.r2_account_id,
                self.r2_access_key_id,
                self.r2_secret_access_key,
                self.r2_bucket_name,
            )
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
