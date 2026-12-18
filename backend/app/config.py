from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "document_query"

    max_upload_mb: int = 10

    # Signs login tokens. Required: the app refuses to start without one.
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 60 * 24

    # Leave the key empty to use the credentials the Anthropic SDK finds itself,
    # such as an `ant auth login` profile.
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-opus-5-5"
    llm_timeout_seconds: float = 120

    # Web research: at most this many searches per question, and optionally only these sites
    # (comma-separated, e.g. "gov.uk,coursera.org"). Empty means any site.
    research_max_searches: int = Field(default=5, ge=1, le=10)
    research_allowed_domains: str = ""

    # Daily AI budget per user (resets at midnight UTC). A request is one question or chat
    # message; tokens and searches are totalled over everything Claude did for it.
    ai_daily_requests: int = Field(default=100, ge=1)
    ai_daily_tokens: int = Field(default=1_000_000, ge=1000)
    ai_daily_web_searches: int = Field(default=40, ge=0)

    # Sign-in protection: this many wrong passwords for one account from one address, then a wait.
    login_max_failures: int = Field(default=5, ge=1)
    login_window_minutes: int = Field(default=15, ge=1)
    # Sessions live in an HttpOnly cookie. Set true when the site is served over https.
    cookie_secure: bool = False

    embedding_model: str = "nomic-ai/nomic-embed-text-v1.5-Q"
    embedding_cache_dir: Path = BACKEND_DIR / ".model_cache"

    @property
    def allowed_research_domains(self) -> list[str]:
        return [d.strip().lower() for d in self.research_allowed_domains.split(",") if d.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def database_url(self, *, include_database: bool = True) -> URL:
        # URL.create escapes special characters in the password for us.
        return URL.create(
            "mysql+aiomysql",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name if include_database else None,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
