from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "robot-api"
    sqlite_path: str = "data/app.db"
    chroma_path: str = "data/chroma"

    # 通义千问配置
    dashscope_api_key: str | None = None
    qwen_model: str = "qwen-turbo"

    # 对话配置
    conversation_history_rounds: int = 5

    @property
    def sqlite_url(self) -> str:
        path = (_project_root() / self.sqlite_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path.as_posix()}"

    @property
    def chroma_dir(self) -> Path:
        d = (_project_root() / self.chroma_path).resolve()
        d.mkdir(parents=True, exist_ok=True)
        return d


settings = Settings()