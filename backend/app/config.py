from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    groq_api_key: str | None = None
    groq_model: str = "openai/gpt-oss-20b"
    frontend_origins: str = "http://127.0.0.1:5500,http://localhost:5500,http://127.0.0.1:5501,http://localhost:5501"
    vision_model: str = "qwen/qwen3.8-27b"

    chat_context_messages: int = 12
    chat_context_token_budget: int = 12000
    chat_max_completion_tokens: int = 1024

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()