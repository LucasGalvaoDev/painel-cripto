"""
Testes das métricas derivadas: contexto, fase Wyckoff, score e playbook.
Dados sintéticos — zero dependências externas.
"""

from __future__ import annotations

import pytest

from app.score.context import calc_asset_context, calc_btc_trend, calc_local_regime
from app.score.engine import (
    calc_playbook,
    calc_relative_strength,
    calc_score,
    run_score_engine,
)
from app.score.phase import calc_quality, calc_wyckoff_phase


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_klines(prices: list[float], spread: float = 0.002) -> list[dict]:
    result = []
    for i, p in enumerate(prices):
        result.append({
            "open_time": i * 3_600_000,
            "open":  p * (1 - spread / 2),
            "high":  p * (1 + spread),
            "low":   p * (1 - spread),
            "close": p,
            "volume": 1000.0,
            "close_time": i * 3_600_000 + 3_599_999,
            "is_closed": True,
        })
    return result


def trending_up(n: int = 50, start: float = 100.0) -> list[dict]:
    return make_klines([start + i for i in range(n)])


def trending_down(n: int = 50, start: float = 150.0) -> list[dict]:
    return make_klines([start - i for i in range(n)])


def flat(n: int = 50, price: float = 100.0, spread: float = 0.002) -> list[dict]:
    result = []
    for i in range(n):
        result.append({
            "open_time": i * 3_600_000,
            "open":  price * (1 - spread / 2),
            "high":  price * (1 + spread),
            "low":   price * (1 - spread),
            "close": price,
            "volume": 800.0,  # abaixo de 1000 (SMA) → volume_ratio < 1
            "close_time": i * 3_600_000 + 3_599_999,
            "is_closed": True,
        })
    return result


# ── BTC Trend ─────────────────────────────────────────────────────────────────

def test_btc_trend_up():
    assert calc_btc_trend(120.0, 110.0, 100.0) == "UP"


def test_btc_trend_down():
    assert calc_btc_trend(80.0, 90.0, 100.0) == "DOWN"


def test_btc_trend_neutral_mixed():
    # price > ema21 mas ema21 < ema50 → não é UP nem DOWN
    assert calc_btc_trend(115.0, 110.0, 120.0) == "NEUTRAL"


def test_btc_trend_neutral_no_emas():
    assert calc_btc_trend(100.0, None, None) == "NEUTRAL"


def test_btc_trend_neutral_partial():
    assert calc_btc_trend(100.0, 95.0, None) == "NEUTRAL"


# ── Asset Context ─────────────────────────────────────────────────────────────

def test_context_bull():
    assert calc_asset_context(120.0, 110.0, 100.0, squeeze_on=False) == "BULL"


def test_context_bear():
    assert calc_asset_context(80.0, 90.0, 100.0, squeeze_on=False) == "BEAR"


def test_context_bull_squeeze():
    assert calc_asset_context(120.0, 110.0, 100.0, squeeze_on=True) == "BULL_SQUEEZE"


def test_context_bear_squeeze():
    assert calc_asset_context(80.0, 90.0, 100.0, squeeze_on=True) == "BEAR_SQUEEZE"


def test_context_neutral():
    # price entre as EMAs
    assert calc_asset_context(105.0, 110.0, 100.0, squeeze_on=False) == "NEUTRAL"


def test_context_neutral_no_emas():
    assert calc_asset_context(100.0, None, None) == "NEUTRAL"


def test_context_squeeze_none_nao_ativa():
    # squeeze_on=None não deve ativar squeeze
    result = calc_asset_context(120.0, 110.0, 100.0, squeeze_on=None)
    assert result == "BULL"


# ── Local Regime ──────────────────────────────────────────────────────────────

def test_regime_risk_on_uptrend():
    assert calc_local_regime("UP") == "RISK-ON"


def test_regime_risk_off_downtrend():
    assert calc_local_regime("DOWN") == "RISK-OFF"


def test_regime_neutral_atr_baixo():
    # ATR baixo em tendência neutra → RISK-ON (mercado calmo)
    assert calc_local_regime("NEUTRAL", atr=1.0, price=100.0) == "RISK-ON"


def test_regime_risk_off_atr_extremo():
    # ATR > 3% do preço em tendência neutra → RISK-OFF
    assert calc_local_regime("NEUTRAL", atr=4.0, price=100.0) == "RISK-OFF"


# ── Wyckoff Phase ─────────────────────────────────────────────────────────────

def _indicators_range(position: float = 0.5) -> dict:
    """Indicadores simulados para mercado em range."""
    return {
        "bb": {"width": 0.03, "upper": 102.0, "mid": 100.0, "lower": 98.0},
        "volume_anomaly": {"ratio": 0.7, "is_anomaly": False, "current": 700.0, "sma": 1000.0},
        "range": {"high": 105.0, "low": 95.0, "width_pct": 10.0, "position": position, "zone": "NearMid"},
    }


def test_wyckoff_range():
    indicators = _indicators_range(position=0.5)
    assert calc_wyckoff_phase(indicators) == "RANGE"


def test_wyckoff_accumulation_hint():
    indicators = _indicators_range(position=0.10)  # <20%
    assert calc_wyckoff_phase(indicators) == "ACCUMULATION_HINT"


def test_wyckoff_distribution_hint():
    indicators = _indicators_range(position=0.90)  # >80%
    assert calc_wyckoff_phase(indicators) == "DISTRIBUTION_HINT"


def test_wyckoff_trending_bb_larga():
    indicators = {
        "bb": {"width": 0.15},
        "volume_anomaly": {"ratio": 0.8},
        "range": {"position": 0.5},
    }
    assert calc_wyckoff_phase(indicators) == "TRENDING"


def test_wyckoff_trending_volume_alto():
    """Volume alto (ratio>=1) com BB estreita → não é RANGE típico → TRENDING."""
    indicators = {
        "bb": {"width": 0.03},
        "volume_anomaly": {"ratio": 1.5},  # volume acima da média
        "range": {"position": 0.5},
    }
    assert calc_wyckoff_phase(indicators) == "TRENDING"


def test_wyckoff_sem_dados_retorna_trending():
    assert calc_wyckoff_phase({}) == "TRENDING"


# ── Quality ───────────────────────────────────────────────────────────────────

def test_quality_trending_zero():
    assert calc_quality("TRENDING", "BULL", 80.0) == 0


def test_quality_range_sem_alinhamento():
    assert calc_quality("RANGE", "BULL", 80.0) == 80


def test_quality_accumulation_alinhado_score_alto():
    assert calc_quality("ACCUMULATION_HINT", "BULL", 75.0) == 100


def test_quality_accumulation_alinhado_score_baixo():
    assert calc_quality("ACCUMULATION_HINT", "BULL", 65.0) == 80


def test_quality_accumulation_contexto_errado():
    # contexto BEAR em acumulação → qualidade 80, não 100
    assert calc_quality("ACCUMULATION_HINT", "BEAR", 80.0) == 80


def test_quality_distribution_alinhado():
    assert calc_quality("DISTRIBUTION_HINT", "BEAR", 75.0) == 100


def test_quality_distribution_bull_squeeze_alinhado():
    # BULL_SQUEEZE não alinha com distribuição
    assert calc_quality("DISTRIBUTION_HINT", "BULL_SQUEEZE", 80.0) == 80


# ── Score Numérico ────────────────────────────────────────────────────────────

def test_score_neutro_sem_dados():
    assert calc_score() == 50.0


def test_score_so_rsi():
    s = calc_score(rsi=70.0)
    assert isinstance(s, float)
    assert 0 <= s <= 100


def test_score_rsi_alto_bullish():
    """RSI alto → score deve ser alto."""
    s = calc_score(rsi=80.0)
    assert s > 60


def test_score_rsi_baixo_bearish():
    """RSI baixo → score deve ser baixo."""
    s = calc_score(rsi=20.0)
    assert s < 40


def test_score_completo_bullish():
    """Todos sinais bullish → score deve ser alto (>70)."""
    s = calc_score(
        rsi=70.0,
        oi_delta=6.0,       # OI crescendo muito
        lsr_ratio=0.7,      # poucos longs (contrarian bullish)
        funding_rate=-0.0002,  # funding negativo
        force_vs_btc=15.0,  # +15% vs BTC
    )
    assert s > 70, f"Score bullish esperado >70, got {s}"


def test_score_completo_bearish():
    """Todos sinais bearish → score deve ser baixo (<40)."""
    s = calc_score(
        rsi=25.0,
        oi_delta=-5.0,      # OI caindo
        lsr_ratio=1.5,      # muitos longs (contrarian bearish)
        funding_rate=0.001,  # funding alto (longs pagando)
        force_vs_btc=-20.0, # -20% vs BTC
    )
    assert s < 40, f"Score bearish esperado <40, got {s}"


def test_score_bounds():
    s = calc_score(rsi=100.0, oi_delta=10.0, lsr_ratio=0.5,
                   funding_rate=-0.001, force_vs_btc=30.0)
    assert 0 <= s <= 100


# ── Força Relativa ────────────────────────────────────────────────────────────

def test_relative_strength_ativo_supera_btc():
    asset = make_klines([100.0, 115.0])   # +15%
    btc   = make_klines([100.0, 105.0])   # +5%
    rs = calc_relative_strength(asset, btc)
    assert rs is not None
    assert abs(rs - 10.0) < 0.1


def test_relative_strength_ativo_perde_pro_btc():
    asset = make_klines([100.0, 98.0])    # -2%
    btc   = make_klines([100.0, 105.0])   # +5%
    rs = calc_relative_strength(asset, btc)
    assert rs is not None
    assert rs < 0


def test_relative_strength_insuficiente_retorna_none():
    asset = make_klines([100.0])  # só 1 candle
    btc   = make_klines([100.0, 105.0])
    assert calc_relative_strength(asset, btc) is None


def test_relative_strength_igual():
    asset = make_klines([100.0, 110.0])
    btc   = make_klines([100.0, 110.0])
    rs = calc_relative_strength(asset, btc)
    assert rs is not None
    assert abs(rs) < 0.01


# ── Playbook ──────────────────────────────────────────────────────────────────

def test_playbook_fade_low():
    assert calc_playbook("BULL", "NearLow", score=75.0, quality=80) == "FADE_LOW"


def test_playbook_fade_high():
    assert calc_playbook("BEAR", "NearHigh", score=75.0, quality=80) == "FADE_HIGH"


def test_playbook_bull_squeeze_fade_low():
    assert calc_playbook("BULL_SQUEEZE", "NearLow", score=75.0, quality=80) == "FADE_LOW"


def test_playbook_quality_baixa_none():
    """Quality < 80 → sem playbook."""
    assert calc_playbook("BULL", "NearLow", score=75.0, quality=0) is None


def test_playbook_score_baixo_none():
    """Score < 70 → sem playbook."""
    assert calc_playbook("BULL", "NearLow", score=65.0, quality=80) is None


def test_playbook_zona_errada_none():
    """Contexto BULL mas zona NearHigh → sem playbook."""
    assert calc_playbook("BULL", "NearHigh", score=75.0, quality=80) is None


def test_playbook_contexto_neutro_none():
    assert calc_playbook("NEUTRAL", "NearLow", score=75.0, quality=80) is None


# ── run_score_engine ──────────────────────────────────────────────────────────

def test_engine_dados_insuficientes():
    klines = trending_up(5)
    assert run_score_engine(klines) == {}


def test_engine_retorna_campos_essenciais():
    klines = trending_up(50)
    result = run_score_engine(klines)
    assert result  # não vazio
    for key in ("score", "context", "phase", "quality", "playbook",
                "btc_trend", "local_regime", "zone"):
        assert key in result, f"Campo ausente: {key}"


def test_engine_score_dentro_dos_limites():
    klines = trending_up(50)
    result = run_score_engine(klines)
    assert 0 <= result["score"] <= 100


def test_engine_uptrend_contexto_bull():
    klines = trending_up(50)
    result = run_score_engine(klines)
    assert result["context"] in ("BULL", "BULL_SQUEEZE")


def test_engine_downtrend_contexto_bear():
    klines = trending_down(50)
    result = run_score_engine(klines)
    assert result["context"] in ("BEAR", "BEAR_SQUEEZE")


def test_engine_com_derivativos():
    klines = trending_up(50)
    result = run_score_engine(
        klines,
        oi_data={"oi_usdt": 110_000_000.0},
        oi_prev={"oi_usdt": 100_000_000.0},
        lsr_data={"long_pct": 45.0, "short_pct": 55.0, "ratio": 0.82},
        funding_data={"rate": -0.0001},
    )
    assert result["oi_delta"] is not None
    assert abs(result["oi_delta"] - 10.0) < 0.1


def test_engine_com_btc_klines():
    klines = make_klines([100.0 + i for i in range(50)])
    btc    = make_klines([100.0 + i * 0.5 for i in range(50)])  # BTC sobe menos
    result = run_score_engine(klines, btc_klines=btc)
    assert result["force_vs_btc"] is not None
    assert result["force_vs_btc"] > 0  # ativo subiu mais que BTC


def test_engine_flat_fase_range():
    """Mercado lateral com spread mínimo deve identificar RANGE ou ACC/DIST."""
    # Primeiros 40 candles vol=1000, últimos 10 vol=400 → SMA(14) ≈ 714, ratio ≈ 0.56 < 1.0
    result_list = []
    for i in range(50):
        p = 100.0
        vol = 400.0 if i >= 40 else 1000.0
        result_list.append({
            "open_time": i * 3_600_000,
            "open": p * 0.9995,
            "high": p * 1.0005,
            "low":  p * 0.9995,
            "close": p,
            "volume": vol,
            "close_time": i * 3_600_000 + 3_599_999,
            "is_closed": True,
        })
    result = run_score_engine(result_list)
    assert result.get("phase") in ("RANGE", "ACCUMULATION_HINT", "DISTRIBUTION_HINT")
