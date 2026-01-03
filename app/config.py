from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_path: str = "observability.db"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
