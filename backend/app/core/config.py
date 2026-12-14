from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path
from typing import List

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent.resolve()


class Settings(BaseSettings):
    m365_direct_line_secret: str = Field(default="", alias="M365_DIRECT_LINE_SECRET")
    m365_direct_line_endpoint: str = Field(
        default="https://directline.botframework.com/v3/directline",
        alias="M365_DIRECT_LINE_ENDPOINT",
    )

    app_name: str = Field(default="M365 HLD Agent Platform", alias="APP_NAME")
    app_version: str = Field(default="2.0.0", alias="APP_VERSION")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    debug: bool = Field(default=True, alias="DEBUG")

    database_url: str = Field(
        default=f"sqlite+aiosqlite:///{PROJECT_ROOT}/data/db/hld_platform_v2.db",
        alias="DATABASE_URL",
    )
    documents_dir: Path = Field(
        default=PROJECT_ROOT / "data" / "documents",
        alias="DOCUMENTS_DIR",
    )

    hybrid_alpha: float = Field(default=0.65, alias="HYBRID_ALPHA")
    default_top_k: int = Field(default=8, alias="DEFAULT_TOP_K")

    secret_key: str = Field(default="dev-secret-change-me", alias="SECRET_KEY")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000", "http://127.0.0.1:8000"],
        alias="CORS_ORIGINS",
    )

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"
        extra = "ignore"

    def ensure_dirs(self):
        self.documents_dir.mkdir(parents=True, exist_ok=True)
        (PROJECT_ROOT / "data" / "db").mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()