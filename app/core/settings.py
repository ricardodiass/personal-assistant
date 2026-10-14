
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Assistant"
    app_env: str = "development"
    app_debug: bool = True
    database_url: str = "postgresql://user:password@localhost:5432/personal_assistant"

    whatsapp_verify_token: str = "change_me"
    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_auto_reply_enabled: bool = False
    whatsapp_allowed_senders: str = ""
    whatsapp_api_version: str = "v26.0"
    whatsapp_alert_recipient: str = ""
    whatsapp_alert_trigger_token: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
