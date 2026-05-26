"""
Indicadores técnicos calculados localmente via pandas-ta.
Todas as funções recebem uma lista de klines do MarketStore e retornam
valores prontos para consumo pela API e pelo score engine.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# pandas-ta usa numpy.NaN que foi removido no NumPy 2.0 — patch de compatibilidade
if not hasattr(np, "NaN"):
    np.NaN = np.nan  # type: ignore[attr-defined]

import pandas_ta as ta  # noqa: E402
from loguru import logger


# ── Helpers ───────────────────────────────────────────────────────────────────

def klines_to_df(klines: list[dict]) -> pd.DataFrame:
    """Converte lista de klines do store em DataFrame com colunas OHLCV."""
    if not klines:
        return pd.DataFrame()
    df = pd.DataFrame(klines)
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.reset_index(drop=True)


def _last(series: pd.Series | None) -> float | None:
    """Retorna o último valor válido de uma Series, ou None."""
    if series is None or series.empty:
        return None
    val = series.iloc[-1]
    return float(val) if not pd.isna(val) else None


# ── RSI ───────────────────────────────────────────────────────────────────────

def calc_rsi(df: pd.DataFrame, period: int = 14) -> float | None:
    """RSI de Wilder. Retorna valor 0-100 ou None se dados insuficientes."""
    if len(df) < period + 1:
        return None
    val = _last(ta.rsi(df["close"], length=period))
    return round(val, 1) if val is not None else None


# ── EMAs ──────────────────────────────────────────────────────────────────────

def calc_ema(df: pd.DataFrame, period: int) -> float | None:
    """EMA de qualquer período."""
    if len(df) < period:
        return None
    val = _last(ta.ema(df["close"], length=period))
    return round(val, 6) if val is not None else None


def calc_emas(df: pd.DataFrame) -> dict[str, float | None]:
    """Calcula EMA 21, 50 e 200 de uma vez."""
    return {
        "ema_21": calc_ema(df, 21),
        "ema_50": calc_ema(df, 50),
        "ema_200": calc_ema(df, 200),
    }


# ── Bollinger Bands ───────────────────────────────────────────────────────────

def calc_bb(df: pd.DataFrame, period: int = 20, std: float = 2.0) -> dict | None:
    """
    Bollinger Bands. Retorna dict com upper/mid/lower/width ou None.
    width = (upper - lower) / mid  (BB width normalizada)
    """
    if len(df) < period:
        return None
    bb = ta.bbands(df["close"], length=period, std=std)
    if bb is None or bb.empty:
        return None
    row = bb.iloc[-1]
    # Descobre nomes de colunas dinamicamente (evita hardcode de versão)
    upper_col = next((c for c in bb.columns if c.startswith("BBU_")), None)
    mid_col   = next((c for c in bb.columns if c.startswith("BBM_")), None)
    lower_col = next((c for c in bb.columns if c.startswith("BBL_")), None)
    if not all([upper_col, mid_col, lower_col]):
        return None
    upper, mid, lower = row[upper_col], row[mid_col], row[lower_col]
    if any(pd.isna(v) for v in (upper, mid, lower)):
        return None
    width = (upper - lower) / mid if mid else 0.0
    return {
        "upper": round(float(upper), 6),
        "mid":   round(float(mid),   6),
        "lower": round(float(lower), 6),
        "width": round(float(width), 6),  # <0.05 = range apertado (candidato a squeeze)
    }


# ── ATR ───────────────────────────────────────────────────────────────────────

def calc_atr(df: pd.DataFrame, period: int = 14) -> float | None:
    """Average True Range — mede volatilidade absoluta."""
    if len(df) < period + 1:
        return None
    val = _last(ta.atr(df["high"], df["low"], df["close"], length=period))
    return round(val, 6) if val is not None else None


# ── Keltner Channels ──────────────────────────────────────────────────────────

def calc_keltner(
    df: pd.DataFrame, period: int = 20, scalar: float = 1.5
) -> dict | None:
    """Keltner Channels (EMA ± scalar × ATR). Usado pelo TTM Squeeze."""
    if len(df) < period + 1:
        return None
    kc = ta.kc(df["high"], df["low"], df["close"], length=period, scalar=scalar)
    if kc is None or kc.empty:
        return None
    row = kc.iloc[-1]
    upper_col = next((c for c in kc.columns if "KCUe" in c), None)
    lower_col = next((c for c in kc.columns if "KCLe" in c), None)
    mid_col   = next((c for c in kc.columns if "KCBe" in c), None)
    if not all([upper_col, lower_col]):
        return None
    upper, lower = row[upper_col], row[lower_col]
    if any(pd.isna(v) for v in (upper, lower)):
        return None
    return {
        "upper": round(float(upper), 6),
        "lower": round(float(lower), 6),
        "mid":   round(float(row[mid_col]), 6) if mid_col else None,
    }


# ── TTM Squeeze ───────────────────────────────────────────────────────────────

def calc_squeeze(df: pd.DataFrame) -> dict | None:
    """
    TTM Squeeze: detecta quando BB está DENTRO dos Keltner Channels.
    squeeze_on=True → mercado coiling, prestes a explodir em alguma direção.
    Usado para marcar contexto como BULL(SQUEEZE) ou BEAR(SQUEEZE).
    """
    bb = calc_bb(df, period=20, std=2.0)
    kc = calc_keltner(df, period=20, scalar=1.5)
    if bb is None or kc is None:
        return None
    # BB dentro de KC = SQUEEZE ON
    squeeze_on = (bb["upper"] < kc["upper"]) and (bb["lower"] > kc["lower"])
    return {
        "squeeze_on": squeeze_on,
        "bb_width": bb["width"],
        "bb_upper": bb["upper"],
        "bb_lower": bb["lower"],
        "kc_upper": kc["upper"],
        "kc_lower": kc["lower"],
    }


# ── Volume Anomaly ────────────────────────────────────────────────────────────

def calc_volume_anomaly(df: pd.DataFrame, period: int = 14) -> dict | None:
    """
    Detecta anomalias de volume comparando volume atual com SMA(14).
    ratio > 2.0 → anomalia (mais que o dobro da média).
    """
    if len(df) < period + 1:
        return None
    vol_sma = ta.sma(df["volume"], length=period)
    if vol_sma is None or vol_sma.empty:
        return None
    sma_val = _last(vol_sma)
    if sma_val is None or sma_val == 0:
        return None
    current = float(df["volume"].iloc[-1])
    ratio = round(current / sma_val, 1)
    return {
        "current": round(current, 2),
        "sma": round(sma_val, 2),
        "ratio": ratio,
        "is_anomaly": ratio >= 2.0,
    }


# ── Range Detection ───────────────────────────────────────────────────────────

def calc_range(df: pd.DataFrame, lookback: int = 50) -> dict | None:
    """
    Detecta o range de preço nos últimos N candles.
    Retorna min, max, width_pct e a posição do preço atual dentro do range
    (zone: NearLow <30%, NearMid 30-70%, NearHigh >70%).
    """
    if len(df) < 5:
        return None
    window = df.tail(lookback)
    high = float(window["high"].max())
    low  = float(window["low"].min())
    if high == low:
        return None
    close = float(df["close"].iloc[-1])
    width_pct = round((high - low) / low * 100, 2)
    position = (close - low) / (high - low)  # 0.0 a 1.0
    if position < 0.30:
        zone = "NearLow"
    elif position > 0.70:
        zone = "NearHigh"
    else:
        zone = "NearMid"
    return {
        "high": round(high, 6),
        "low": round(low, 6),
        "width_pct": width_pct,
        "position": round(position, 3),
        "zone": zone,
    }


# ── Cálculo Completo ──────────────────────────────────────────────────────────

def calc_all(klines: list[dict]) -> dict:
    """
    Calcula todos os indicadores a partir de uma lista de klines.
    Retorna dict vazio se não houver dados suficientes (mínimo 20 candles).
    """
    df = klines_to_df(klines)
    if df.empty or len(df) < 20:
        return {}

    result: dict = {}
    try:
        result["rsi"]            = calc_rsi(df)
        result.update(calc_emas(df))
        result["bb"]             = calc_bb(df)
        result["atr"]            = calc_atr(df)
        result["squeeze"]        = calc_squeeze(df)
        result["volume_anomaly"] = calc_volume_anomaly(df)
        result["range"]          = calc_range(df)
    except Exception as e:
        logger.warning(f"calc_all erro: {e}")

    return result
