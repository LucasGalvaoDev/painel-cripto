"""
Testes dos indicadores técnicos com dados sintéticos controlados.
Não dependem de Redis, Binance ou qualquer serviço externo.
"""

from __future__ import annotations

import pytest

from app.indicators.ta import (
    calc_all,
    calc_atr,
    calc_bb,
    calc_ema,
    calc_range,
    calc_rsi,
    calc_squeeze,
    calc_volume_anomaly,
    klines_to_df,
)


# ── Helpers de fixture ────────────────────────────────────────────────────────

def make_klines(
    prices: list[float],
    volumes: list[float] | None = None,
    spread: float = 0.002,
) -> list[dict]:
    """Gera klines sintéticos a partir de uma lista de preços de fechamento."""
    result = []
    for i, p in enumerate(prices):
        vol = (volumes[i] if volumes else 1000.0)
        result.append({
            "open_time": i * 3_600_000,
            "open":  p * (1 - spread / 2),
            "high":  p * (1 + spread),
            "low":   p * (1 - spread),
            "close": p,
            "volume": vol,
            "close_time": i * 3_600_000 + 3_599_999,
            "is_closed": True,
        })
    return result


def trending_up(n: int = 50, start: float = 100.0) -> list[dict]:
    """N candles subindo linearmente."""
    return make_klines([start + i for i in range(n)])


def trending_down(n: int = 50, start: float = 150.0) -> list[dict]:
    """N candles caindo linearmente."""
    return make_klines([start - i for i in range(n)])


def flat(n: int = 50, price: float = 100.0) -> list[dict]:
    """N candles laterais (mesmo preço)."""
    return make_klines([price] * n)


# ── klines_to_df ──────────────────────────────────────────────────────────────

def test_klines_to_df_empty():
    df = klines_to_df([])
    assert df.empty


def test_klines_to_df_columns():
    df = klines_to_df(trending_up(5))
    for col in ("open", "high", "low", "close", "volume"):
        assert col in df.columns


# ── RSI ───────────────────────────────────────────────────────────────────────

def test_rsi_insuficiente_retorna_none():
    df = klines_to_df(trending_up(10))  # menos de 15
    assert calc_rsi(df) is None


def test_rsi_uptrend_acima_de_50():
    df = klines_to_df(trending_up(40))
    rsi = calc_rsi(df)
    assert rsi is not None
    assert 50 < rsi <= 100, f"RSI em uptrend esperado >50, got {rsi}"


def test_rsi_downtrend_abaixo_de_50():
    df = klines_to_df(trending_down(40))
    rsi = calc_rsi(df)
    assert rsi is not None
    assert 0 <= rsi < 50, f"RSI em downtrend esperado <50, got {rsi}"


def test_rsi_bounds():
    df = klines_to_df(trending_up(30))
    rsi = calc_rsi(df)
    assert rsi is not None
    assert 0.0 <= rsi <= 100.0


# ── EMA ───────────────────────────────────────────────────────────────────────

def test_ema_insuficiente_retorna_none():
    df = klines_to_df(trending_up(10))
    assert calc_ema(df, 21) is None


def test_ema_retorna_float():
    df = klines_to_df(trending_up(50))
    assert isinstance(calc_ema(df, 21), float)


def test_ema_uptrend_ema21_abaixo_do_preco():
    """Em uptrend, EMA21 deve estar abaixo do preço atual (lag da média)."""
    klines = trending_up(50)
    df = klines_to_df(klines)
    ema = calc_ema(df, 21)
    preco_atual = klines[-1]["close"]
    assert ema is not None
    assert ema < preco_atual


# ── Bollinger Bands ───────────────────────────────────────────────────────────

def test_bb_insuficiente_retorna_none():
    df = klines_to_df(trending_up(10))
    assert calc_bb(df) is None


def test_bb_estrutura():
    df = klines_to_df(trending_up(50))
    bb = calc_bb(df)
    assert bb is not None
    assert "upper" in bb and "mid" in bb and "lower" in bb and "width" in bb


def test_bb_upper_maior_que_lower():
    df = klines_to_df(trending_up(50))
    bb = calc_bb(df)
    assert bb is not None
    assert bb["upper"] > bb["mid"] > bb["lower"]


def test_bb_width_positivo():
    df = klines_to_df(trending_up(50))
    bb = calc_bb(df)
    assert bb is not None
    assert bb["width"] > 0


# ── ATR ───────────────────────────────────────────────────────────────────────

def test_atr_retorna_float_positivo():
    df = klines_to_df(trending_up(30))
    atr = calc_atr(df)
    assert atr is not None
    assert atr > 0


def test_atr_volatilidade_maior_em_range_amplo():
    """Klines com spread alto devem ter ATR maior."""
    klines_estreito = make_klines([100.0] * 30, spread=0.001)
    klines_largo    = make_klines([100.0] * 30, spread=0.05)
    df_e = klines_to_df(klines_estreito)
    df_l = klines_to_df(klines_largo)
    atr_e = calc_atr(df_e)
    atr_l = calc_atr(df_l)
    assert atr_e is not None and atr_l is not None
    assert atr_l > atr_e


# ── TTM Squeeze ───────────────────────────────────────────────────────────────

def test_squeeze_estrutura():
    df = klines_to_df(flat(50))
    sq = calc_squeeze(df)
    assert sq is not None
    assert "squeeze_on" in sq
    assert isinstance(sq["squeeze_on"], bool)


def test_squeeze_on_em_mercado_lateral_apertado():
    """Mercado flat com spread mínimo → BB estreita → squeeze ON."""
    klines = make_klines([100.0] * 50, spread=0.0005)
    df = klines_to_df(klines)
    sq = calc_squeeze(df)
    assert sq is not None
    assert sq["squeeze_on"] is True


def test_squeeze_off_em_tendencia_forte():
    """
    Tendência forte (50→99, passo 1) com spread de candle mínimo:
    BB larga porque std dev do range é alta (~5.7),
    KC estreita porque ATR é baixo (~1 por candle).
    BB upper > KC upper → squeeze OFF.
    """
    prices = [float(p) for p in range(50, 100)]  # 50 candles subindo
    klines = make_klines(prices, spread=0.001)
    df = klines_to_df(klines)
    sq = calc_squeeze(df)
    assert sq is not None
    assert sq["squeeze_on"] is False


# ── Volume Anomaly ────────────────────────────────────────────────────────────

def test_volume_anomaly_estrutura():
    klines = make_klines([100.0] * 30)
    df = klines_to_df(klines)
    va = calc_volume_anomaly(df)
    assert va is not None
    assert "ratio" in va and "is_anomaly" in va


def test_volume_normal_nao_e_anomalia():
    klines = make_klines([100.0] * 30, volumes=[1000.0] * 30)
    df = klines_to_df(klines)
    va = calc_volume_anomaly(df)
    assert va is not None
    assert va["is_anomaly"] is False


def test_volume_spike_e_anomalia():
    """Último candle com volume 5x a média → anomalia."""
    volumes = [1000.0] * 29 + [5000.0]
    klines = make_klines([100.0] * 30, volumes=volumes)
    df = klines_to_df(klines)
    va = calc_volume_anomaly(df)
    assert va is not None
    assert va["is_anomaly"] is True
    assert va["ratio"] >= 2.0


# ── Range Detection ───────────────────────────────────────────────────────────

def test_range_estrutura():
    df = klines_to_df(trending_up(50))
    r = calc_range(df)
    assert r is not None
    for key in ("high", "low", "width_pct", "position", "zone"):
        assert key in r


def test_range_high_maior_que_low():
    df = klines_to_df(trending_up(50))
    r = calc_range(df)
    assert r is not None
    assert r["high"] > r["low"]


def test_range_zone_nearlow():
    """Preço no mínimo → zone deve ser NearLow."""
    # Preços sobem e depois voltam pro começo
    prices = list(range(100, 150)) + [100]
    df = klines_to_df(make_klines(prices))
    r = calc_range(df)
    assert r is not None
    assert r["zone"] == "NearLow"


def test_range_zone_nearhigh():
    """Preço no máximo → zone deve ser NearHigh."""
    prices = list(range(100, 150)) + [149]
    df = klines_to_df(make_klines(prices))
    r = calc_range(df)
    assert r is not None
    assert r["zone"] == "NearHigh"


# ── calc_all ──────────────────────────────────────────────────────────────────

def test_calc_all_dados_insuficientes():
    klines = trending_up(5)
    assert calc_all(klines) == {}


def test_calc_all_retorna_todos_campos():
    klines = trending_up(50)
    result = calc_all(klines)
    assert result  # não vazio
    for key in ("rsi", "ema_21", "ema_50", "bb", "atr", "squeeze", "volume_anomaly", "range"):
        assert key in result, f"Campo ausente: {key}"


def test_calc_all_tipos():
    klines = trending_up(50)
    result = calc_all(klines)
    assert isinstance(result.get("rsi"), float)
    assert isinstance(result.get("ema_21"), float)
    assert isinstance(result.get("bb"), dict)
    assert isinstance(result.get("atr"), float)
    assert isinstance(result.get("squeeze"), dict)
    assert isinstance(result.get("volume_anomaly"), dict)
    assert isinstance(result.get("range"), dict)
