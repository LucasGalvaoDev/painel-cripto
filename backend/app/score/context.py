"""
Métricas de contexto de mercado: BTC Trend, Asset Context, Regime Local.
Todas as funções são puras — sem I/O, sem side-effects.
"""

from __future__ import annotations


def calc_btc_trend(
    price: float,
    ema_21: float | None,
    ema_50: float | None,
) -> str:
    """
    Tendência baseada em EMA 21/50 vs preço.
    UP   : price > EMA21 > EMA50
    DOWN : price < EMA21 < EMA50
    NEUTRAL: qualquer outra configuração
    """
    if ema_21 is None or ema_50 is None:
        return "NEUTRAL"
    if price > ema_21 > ema_50:
        return "UP"
    if price < ema_21 < ema_50:
        return "DOWN"
    return "NEUTRAL"


def calc_asset_context(
    price: float,
    ema_21: float | None,
    ema_50: float | None,
    squeeze_on: bool | None = None,
) -> str:
    """
    Contexto do ativo combinando tendência EMA com TTM Squeeze.
    BULL_SQUEEZE / BEAR_SQUEEZE / BULL / BEAR / NEUTRAL
    """
    trend = calc_btc_trend(price, ema_21, ema_50)
    squeezing = squeeze_on is True

    if trend == "UP":
        return "BULL_SQUEEZE" if squeezing else "BULL"
    if trend == "DOWN":
        return "BEAR_SQUEEZE" if squeezing else "BEAR"
    return "NEUTRAL"


def calc_local_regime(
    trend: str,
    atr: float | None = None,
    price: float | None = None,
) -> str:
    """
    Regime local simplificado (sem dominância BTC — disponível na Fase 4).
    RISK-ON  : tendência UP
    RISK-OFF : tendência DOWN ou volatilidade extrema (ATR > 3% do preço)
    """
    if trend == "UP":
        return "RISK-ON"
    if trend == "DOWN":
        return "RISK-OFF"
    # NEUTRAL: decide pelo ATR relativo
    if atr is not None and price is not None and price > 0:
        atr_pct = atr / price
        if atr_pct > 0.03:
            return "RISK-OFF"
    return "RISK-ON"
