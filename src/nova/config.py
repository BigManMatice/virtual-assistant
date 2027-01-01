"""NOVA configuration — loads from environment variables and .env file."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    nova_env: str = Field(default="development")
    nova_database_url: str = Field(
        default="postgresql+psycopg://nova:CHANGE_ME@127.0.0.1:5432/nova"
    )
    nova_secret_backend: str = Field(default="os_keyring")
    nova_default_model: str = Field(default="local-default")
    nova_supervisor_model: str = Field(default="gpt-oss:20b")
    nova_subagent_model: str = Field(default="llama3.2:3b")
    nova_default_model_endpoint: str = Field(default="http://localhost:11434")
    nova_allow_paid_providers: bool = Field(default=False)
    nova_max_spend_eur: float = Field(default=0.0)
    nova_api_host: str = Field(default="127.0.0.1")
    nova_api_port: int = Field(default=8000)
    nova_log_level: str = Field(default="INFO")
    nova_workspace_root: str = Field(default="./workspaces")
    nova_artifact_root: str = Field(default="./artifacts")


settings = Settings()
