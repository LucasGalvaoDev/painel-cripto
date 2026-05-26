"""
Score engine: orquestra todas as métricas derivadas em um único resultado.
Score 0-100 ponderado → >70 Long, <40 Short, 40-70 Neutral.
"""

from __future__ import annotations

from app.indicators.ta import calc_all
from app.score.context import calc_asset_context, calc_btc_trend, calc_local_regime
from app.score.phase import calc_quality, calc_wyckoff_phase


# ── Pesos do Score ────────────────────────────────────────────────────────────

_WEIGHTS = {
    "rsi":   0.25,
    "oi":    0.20,
    "lsr":   0.15,
    "fr":    0.15,
    "force": 0.25,
}


# ── Conversores de componente → 0-100 ─────────────────────────────────────────

def _rsi_to_score(rsi: float) -> float:
    """RSI já é 0-100 — mapeamento direto."""
    return float(rsi)


def _oi_delta_to_score(delta_pct: float) -> float:
    """OI crescente = mercado acumulando posições = bullish."""
    if delta_pct > 5:
        return 80.0
    if delta_pct > 2:
        return 65.0
    if delta_pct > 0:
        return 55.0
    if delta_pct > -2:
        return 45.0
    return 20.0


def _lsr_to_score(ratio: float) -> float:
    """
    Long/Short Ratio — leitura contrária:
    ratio baixo (poucos longs) = contrarian bullish.
    """
    if ratio < 0.80:
        return 75.0
    if ratio < 0.95:
        return 62.0
    if ratio < 1.05:
        return 50.0
    if ratio < 1.20:
        return 38.0
    return 25.0


def _funding_to_score(rate: float) -> float:
    """
    Funding negativo = shorts dominam = contrarian bullish.
    Funding muito positivo = longs aglomerados = bearish.
    rate em decimal (0.0001 = 0.01%).
    """
    if rate < -0.0001:
        return 80.0
    if rate < 0:
        return 65.0
    if rate < 0.0001:
        return 50.0
    if rate < 0.0005:
        return 38.0
    return 20.0


def _force_to_score(delta_vs_btc: float) -> float:
    """
    Força relativa vs BTC em %.
    Normaliza -30%→+30% para 0→100.
    """
    clamped = max(-30.0, min(30.0, delta_vs_btc))
    return (clamped + 30.0) / 60.0 * 100.0


# ── Score Agregado ────────────────────────────────────────────────────────────

def calc_score(
    rsi: float | None = None,
    oi_delta: float | None = None,
    lsr_ratio: float | None = None,
    funding_rate: float | None = None,
    force_vs_btc: float | None = None,
) -> float:
    """
    Score 0-100 ponderado pelos componentes disponíveis.
    Se um componente está ausente, seu peso é redistribuído.
    """
    components: dict[str, tuple[float, float]] = {}  # nome → (valor, peso)

    if rsi is not None:
        components["rsi"] = (_rsi_to_score(rsi), _WEIGHTS["rsi"])
    if oi_delta is not None:
        components["oi"] = (_oi_delta_to_score(oi_delta), _WEIGHTS["oi"])
    if lsr_ratio is not None:
        components["lsr"] = (_lsr_to_score(lsr_ratio), _WEIGHTS["lsr"])
    if funding_rate is not None:
        components["fr"] = (_funding_to_score(funding_rate), _WEIGHTS["fr"])
    if force_vs_btc is not None:
        components["force"] = (_force_to_score(force_vs_btc), _WEIGHTS["force"])

    if not components:
        return 50.0  # neutro quando sem dados

    total_weight = sum(w for _, w in components.values())
    raw = sum(v * w for v, w in components.values())
    return round(raw / total_weight, 1)


# ── Força Relativa vs BTC ─────────────────────────────────────────────────────

def calc_relative_strength(
    asset_klines: list[dict],
    btc_klines: list[dict],
) -> float | None:
    """
    Retorna a performance relativa do ativo vs BTC no período das klines.
    Resultado em % (positivo = ativo superou BTC).
    """
    if len(asset_klines) < 2 or len(btc_klines) < 2:
        return None
    try:
        a_start = float(asset_klines[0]["close"])
        a_end   = float(asset_klines[-1]["close"])
        b_start = float(btc_klines[0]["close"])
        b_end   = float(btc_klines[-1]["close"])
    except (KeyError, ValueError, TypeError):
        return None

    if a_start == 0 or b_start == 0:
        return None

    asset_chg = (a_end - a_start) / a_start * 100
    btc_chg   = (b_end - b_start) / b_start * 100
    return round(asset_chg - btc_chg, 2)


# ── Playbook ──────────────────────────────────────────────────────────────────

def calc_playbook(
    context: str,
    zone: str | None,
    score: float,
    quality: int,
) -> str | None:
    """
    Playbook só aparece quando quality >= 80.
    FADE_LOW  : zone=NearLow  + contexto BULL(*)  + score>=70
    FADE_HIGH : zone=NearHigh + contexto BEAR(*) + score>=70
    """
    if quality < 80 or zone is None or score < 70:
        return None

    if zone == "NearLow" and context in ("BULL", "BULL_SQUEEZE"):
        return "FADE_LOW"
    if zone == "NearHigh" and context in ("BEAR", "BEAR_SQUEEZE"):
        return "FADE_HIGH"
    return None


# ── Pipeline Completo ─────────────────────────────────────────────────────────

def run_score_engine(
    klines: list[dict],
    oi_data: dict | None = None,
    oi_prev: dict | None = None,
    lsr_data: dict | None = None,
    funding_data: dict | None = None,
    btc_klines: list[dict] | None = None,
) -> dict:
    """
    Executa o pipeline completo de scoring para um ativo.

    Parâmetros:
        klines       : histórico de candles do ativo
        oi_data      : OI atual {oi_usdt: float}
        oi_prev      : OI anterior (para calcular delta %)
        lsr_data     : {long_pct, short_pct, ratio}
        funding_data : {rate: float}
        btc_klines   : candles do BTC no mesmo timeframe (para força relativa)

    Retorna dict vazio se dados insuficientes (< 20 candles).
    """
    indicators = calc_all(klines)
    if not indicators:
        return {}

    price = float(klines[-1]["close"]) if klines else None
    if price is None:
        return {}

    # Contexto
    ema_21  = indicators.get("ema_21")
    ema_50  = indicators.get("ema_50")
    squeeze = indicators.get("squeeze") or {}
    squeeze_on = squeeze.get("squeeze_on")

    context       = calc_asset_context(price, ema_21, ema_50, squeeze_on)
    btc_trend_val = calc_btc_trend(price, ema_21, ema_50)
    atr           = indicators.get("atr")
    local_regime  = calc_local_regime(btc_trend_val, atr, price)

    # Fase Wyckoff
    phase = calc_wyckoff_phase(indicators)

    # OI delta %
    oi_delta: float | None = None
    if oi_data and oi_prev:
        curr = oi_data.get("oi_usdt", 0) or 0
        prev = oi_prev.get("oi_usdt", 0) or 0
        if prev != 0:
            oi_delta = round((curr - prev) / prev * 100, 2)

    # Força relativa vs BTC
    force_vs_btc: float | None = None
    if btc_klines:
        force_vs_btc = calc_relative_strength(klines, btc_klines)

    # Score
    lsr_ratio    = lsr_data.get("ratio") if lsr_data else None
    funding_rate = funding_data.get("rate") if funding_data else None

    score = calc_score(
        rsi=indicators.get("rsi"),
        oi_delta=oi_delta,
        lsr_ratio=lsr_ratio,
        funding_rate=funding_rate,
        force_vs_btc=force_vs_btc,
    )

    # Zone e Quality
    range_data = indicators.get("range") or {}
    zone    = range_data.get("zone")
    quality = calc_quality(phase, context, score)

    # Playbook
    playbook = calc_playbook(context, zone, score, quality)

    squeeze_dict = indicators.get("squeeze") or {}
    bb_width_raw = squeeze_dict.get("bb_width")

    return {
        "score":        score,
        "context":      context,
        "phase":        phase,
        "quality":      quality,
        "playbook":     playbook,
        "btc_trend":    btc_trend_val,
        "local_regime": local_regime,
        "force_vs_btc": force_vs_btc,
        "oi_delta":     oi_delta,
        "zone":         zone,
        "bb_width":     round(bb_width_raw, 4) if bb_width_raw is not None else None,
    }
