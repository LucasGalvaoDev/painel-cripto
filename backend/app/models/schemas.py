from datetime import datetime
from pydantic import BaseModel, Field

TIMEFRAMES = ["1m", "5m", "15m", "30m", "1h", "4h", "1d"]
KLINE_BUFFER_SIZE = 200


class Kline(BaseModel):
    open_time: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    close_time: int
    is_closed: bool = True


class Ticker(BaseModel):
    symbol: str
    price: float
    change_24h: float
    high_24h: float
    low_24h: float
    volume_quote_24h: float
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class OpenInterest(BaseModel):
    symbol: str
    oi_usdt: float
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class LongShortRatio(BaseModel):
    symbol: str
    long_pct: float
    short_pct: float
    ratio: float
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class FundingRate(BaseModel):
    symbol: str
    rate: float
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AssetSnapshot(BaseModel):
    symbol: str
    ticker: Ticker | None = None
    oi: OpenInterest | None = None
    lsr: LongShortRatio | None = None
    funding: FundingRate | None = None
    klines_count: dict[str, int] = Field(default_factory=dict)
