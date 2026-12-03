from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personal Assistant"
    app_env: str = "development"
    app_debug: bool = True
    demo_mode: bool = False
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

    # Acesso seguro ao dashboard pessoal
    session_secret_key: str = ""
    dashboard_public_url: str = ""
    dashboard_owner_whatsapp_number: str = ""
    dashboard_access_token_ttl_minutes: int = 10
    dashboard_session_max_age_seconds: int = 43200

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
