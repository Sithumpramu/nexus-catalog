from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "Nexus Catalog"
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    GOOGLE_CLIENT_ID: str
    GEMINI_API_KEY: str
    ADMIN_EMAIL: str = ""
    FRONTEND_URL: str = ""
    # Chat limits (see app/core/rate_limit.py)
    CHAT_LIMIT_PER_MINUTE: int = 10  # per visitor
    CHAT_LIMIT_PER_DAY: int = 30  # per visitor
    CHAT_LIMIT_TOTAL_PER_DAY: int = 200  # all visitors together
    CLIENT_IP_HEADER: str = ""  # header holding the visitor's IP when behind a proxy

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()