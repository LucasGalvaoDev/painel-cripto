"""
Snapshot builder — monta o pacote completo de dados de um ativo.
Combina: ticker, indicadores técnicos, score, RSI multi-tf, derivativos.
"""

from __future__ import annotations

import time

from app.collectors.store import market_store
from app.indicators.ta import calc_rsi, calc_volume_anomaly, klines_to_df
from app.models.schemas import TIMEFRAMES
from app.score.engine import run_score_engine

_SCORE_TF = "1h"  # timeframe padrão para o score principal

# Cache de RSI por (símbolo, tf) para evitar recalcular 7× por ciclo do worker
_rsi_cache: dict[tuple[str, str], tuple[float | None, float]] = {}
_RSI_CACHE_TTL = 55.0  # ligeiramente abaixo do ciclo do worker (60s) para evitar RSI stale

# Cache de OI/LSR anteriores para calcular delta entre ciclos
_prev_oi:  dict[str, dict | None] = {}
_prev_lsr: dict[str, dict | None] = {}

_PREV_UPDATE_INTERVAL = 300.0  # 5 minutos — janela do delta OI/LSR
_prev_state_ts: float = 0.0    # monotonic timestamp da última atualização de prev


def update_prev_state() -> None:
    """
    Captura o estado atual de OI e LSR como "anterior" para o próximo ciclo.
    Só atualiza a cada 5 minutos para que o delta reflita variação real de mercado
    (polling OI = 60s == ciclo = 60s → sem TTL o delta seria sempre ≈ 0).
    Deve ser chamada UMA VEZ por ciclo de computação, antes de processar qualquer TF.
    Garante que todos os TFs do mesmo ciclo enxerguem o mesmo delta consistente.
    """
    global _prev_state_ts
    now = time.monotonic()
    if now - _prev_state_ts < _PREV_UPDATE_INTERVAL and _prev_state_ts > 0:
        return
    _prev_state_ts = now
    for symbol in market_store.active_symbols():
        _prev_oi[symbol]  = market_store.oi(symbol)
        _prev_lsr[symbol] = market_store.lsr(symbol)


def _cached_rsi(symbol: str, tf: str) -> float | None:
    key = (symbol, tf)
    entry = _rsi_cache.get(key)
    if entry and (time.monotonic() - entry[1]) < _RSI_CACHE_TTL:
        return entry[0]
    kl = market_store.klines(symbol, tf)
    value = calc_rsi(klines_to_df(kl)) if kl else None
    _rsi_cache[key] = (value, time.monotonic())
    return value


def build_asset_snapshot(symbol: str, tf: str = _SCORE_TF) -> dict:
    """
    Retorna dict completo para um ativo ou {} se ainda não há ticker.

    Campos retornados:
      symbol, price, change_24h,
      score, context, phase, quality, playbook, zone,
      btc_trend, local_regime, force_vs_btc, oi_delta, lsr_delta,
      rsi_tf  (dict: tf → float|None),
      oi, lsr, funding, liquidations
    """
    ticker = market_store.ticker(symbol)
    if not ticker:
        return {}

    klines   = market_store.klines(symbol, tf)
    btc_klines = (
        market_store.klines("BTCUSDT", tf) if symbol != "BTCUSDT" else []
    )

    # OI e LSR — lê "prev" capturado no início do ciclo por update_prev_state()
    oi_data  = market_store.oi(symbol)
    oi_prev  = _prev_oi.get(symbol)
    lsr_data = market_store.lsr(symbol)
    lsr_prev = _prev_lsr.get(symbol)

    score_data = run_score_engine(
        klines=klines,
        oi_data=oi_data,
        oi_prev=oi_prev,
        lsr_data=lsr_data,
        funding_data=market_store.funding(symbol),
        btc_klines=btc_klines or None,
    )
    if not score_data:
        return {}

    # Delta do L/S Ratio entre ciclos (positivo = LSR subindo)
    lsr_delta: float | None = None
    if lsr_data and lsr_prev:
        curr_r = lsr_data.get("ratio")
        prev_r = lsr_prev.get("ratio")
        if curr_r is not None and prev_r is not None:
            lsr_delta = round(curr_r - prev_r, 4)

    # RSI em todos os timeframes (cache evita recalcular no mesmo ciclo)
    rsi_tf: dict[str, float | None] = {
        timeframe: _cached_rsi(symbol, timeframe) for timeframe in TIMEFRAMES
    }

    # Volume ratio vs SMA(14) no timeframe principal
    vol_data  = calc_volume_anomaly(klines_to_df(klines))
    vol_ratio = round(vol_data["ratio"], 1) if vol_data else None

    # Liquidações do Sharpe (chave sem "USDT"/"BUSD")
    base = symbol.removesuffix("USDT").removesuffix("BUSD")

    return {
        "symbol":     symbol,
        "price":      ticker.get("price"),
        "change_24h": ticker.get("change_24h"),
        **score_data,
        "lsr_delta":    lsr_delta,
        "rsi_tf":       rsi_tf,
        "vol_ratio":    vol_ratio,
        "oi":           oi_data,
        "lsr":          lsr_data,
        "funding":      market_store.funding(symbol),
        "liquidations": market_store.liquidations(base),
    }


def build_all_snapshots(tf: str = _SCORE_TF) -> list[dict]:
    """Snapshots de todos os símbolos ativos no store."""
    result = []
    for sym in market_store.active_symbols():
        snap = build_asset_snapshot(sym, tf)
        if snap:
            result.append(snap)
    return result
