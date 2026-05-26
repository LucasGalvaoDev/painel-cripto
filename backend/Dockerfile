# ── Stage 1: instala dependências de produção ──────────────────────────────
FROM python:3.12-slim AS builder
WORKDIR /build

RUN pip install --no-cache-dir uv

COPY pyproject.toml .
# Compila requirements.txt sem extras [dev]
RUN uv pip compile pyproject.toml -o requirements.txt
# Instala em venv isolada
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# ── Stage 2: imagem final limpa ────────────────────────────────────────────
FROM python:3.12-slim AS production
WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY app/ ./app/

ENV PATH="/opt/venv/bin:$PATH"
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
