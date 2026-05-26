"""Computa o payload do Mapa dos Tubarões (roda em thread pool)."""
from __future__ import annotations

from app.collectors.store import market_store
from app.indicators.ta import calc_volume_anomaly, klines_to_df
from app.score.snapshot import build_asset_snapshot


def build_overview() -> dict:
    btc = build_asset_snapshot("BTCUSDT")
    eth = build_asset_snapshot("ETHUSDT")

    anomalies: list[dict] = []
    for sym in market_store.active_symbols():
        kl = market_store.klines(sym, "1h")
        if not kl:
            continue
        va = calc_volume_anomaly(klines_to_df(kl))
        if va and va.get("is_anomaly"):
            t = market_store.ticker(sym)
            anomalies.append({
                "symbol":     sym,
                "ratio":      va["ratio"],
                "price":      t.get("price") if t else None,
                "change_24h": t.get("change_24h") if t else None,
            })
    anomalies.sort(key=lambda x: x["ratio"], reverse=True)

    return {
        "regime":    market_store.regime(),
        "sentiment": market_store.sentiment(),
        "dominance": market_store.dominance(),
        "btc": {
            "price":         btc.get("price"),
            "change_24h":    btc.get("change_24h"),
            "trend":         btc.get("btc_trend"),
            "local_regime":  btc.get("local_regime"),
            "score":         btc.get("score"),
            "context":       btc.get("context"),
            "liquidations":  market_store.liquidations("BTC"),
        },
        "eth": {
            "price":        eth.get("price"),
            "change_24h":   eth.get("change_24h"),
            "score":        eth.get("score"),
            "context":      eth.get("context"),
            "liquidations": market_store.liquidations("ETH"),
        },
        "volume_anomalies": anomalies[:10],
    }
