from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env from project root regardless of CWD when uvicorn is launched
_ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    log_level: str = "INFO"

    # Binance (opcional — só p/ ordens)
    binance_api_key: str = ""
    binance_secret: str = ""

    # APIs externas
    coingecko_api_key: str = ""
    regime_api_key: str = ""
    cfgi_api_key: str = ""
    sharpe_api_key: str = ""

    # CORS — separar múltiplas origens por vírgula
    cors_origins: str = "http://localhost:5173,http://localhost:4173"

    # Debug — habilita endpoints /api/debug/* (desabilitar em produção)
    debug_mode: bool = False

    # Watchlist — vazio = auto-descoberta de todos os USDT perps da Binance Futures
    watchlist: str = ""

    @property
    def watchlist_symbols(self) -> list[str]:
        return [s.strip() for s in self.watchlist.split(",") if s.strip()]


settings = Settings()
