"""
Detecção de Fase Wyckoff simplificada.
Depende apenas dos indicadores calculados em app/indicators/ta.py.
"""

from __future__ import annotations

# BB width abaixo deste limiar = mercado em compressão (range)
_BB_WIDTH_RANGE = 0.05

# Limiares de posição dentro do range para Acumulação/Distribuição
_ACC_POSITION_MAX = 0.20  # abaixo de 20% → perto da mínima
_DIST_POSITION_MIN = 0.80  # acima de 80% → perto da máxima


def calc_wyckoff_phase(indicators: dict) -> str:
    """
    Classifica a fase de mercado a partir dos indicadores calculados.

    RANGE              : BB estreita + volume abaixo da média
    ACCUMULATION_HINT  : RANGE + preço próximo da mínima histórica (<20%)
    DISTRIBUTION_HINT  : RANGE + preço próximo da máxima histórica (>80%)
    TRENDING           : BB larga (movimento direcional em curso)
    """
    bb = indicators.get("bb") or {}
    volume_anomaly = indicators.get("volume_anomaly") or {}
    range_data = indicators.get("range") or {}

    bb_width = bb.get("width")
    vol_ratio = volume_anomaly.get("ratio")
    position = range_data.get("position")

    # Sem dados suficientes
    if bb_width is None:
        return "TRENDING"

    is_range = bb_width < _BB_WIDTH_RANGE

    # Volume abaixo da média (ratio < 1.0 = volume atual < SMA)
    volume_low = vol_ratio is not None and vol_ratio < 1.0

    if is_range and volume_low:
        if position is not None:
            if position < _ACC_POSITION_MAX:
                return "ACCUMULATION_HINT"
            if position > _DIST_POSITION_MIN:
                return "DISTRIBUTION_HINT"
        return "RANGE"

    return "TRENDING"


def calc_quality(phase: str, context: str, score: float) -> int:
    """
    Quality score para setups de range:
    100 → setup de alta confiança
     80 → setup presente mas sem confirmação total
      0 → sem setup de range

    Regras:
    - Quality 100: fase é ACCUMULATION_HINT ou DISTRIBUTION_HINT
      E contexto alinhado (BULL* para ACC, BEAR* para DIST)
      E score >= 70
    - Quality 80: fase é RANGE (genérico) ou alinhamento parcial
    - Quality 0: fase TRENDING (sem setup de range)
    """
    if phase == "TRENDING":
        return 0

    if phase == "ACCUMULATION_HINT":
        context_ok = context in ("BULL", "BULL_SQUEEZE")
        if context_ok and score >= 70:
            return 100
        return 80

    if phase == "DISTRIBUTION_HINT":
        context_ok = context in ("BEAR", "BEAR_SQUEEZE")
        if context_ok and score >= 70:
            return 100
        return 80

    # RANGE genérico
    return 80
