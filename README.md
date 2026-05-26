# Painel 2.0 — Crypto Dashboard

Painel de análise de criptomoedas em tempo real, 100% gratuito.
Dados de preço, OI, LSR, Funding Rate + indicadores técnicos + scoring proprietário.

## Requisitos

- Python 3.11+
- Node.js 20+
- Docker + Docker Compose
- Redis (via Docker)

## Setup Rápido

### 1. Variáveis de Ambiente

```bash
cp .env.example .env
# Edite .env com suas chaves de API (CoinGecko, Regime API, etc.)
```

### 2. Com Docker (recomendado)

```bash
docker-compose up -d
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Docs API: http://localhost:8000/docs

### 3. Desenvolvimento local (sem Docker)

**Backend:**
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Redis (necessário):**
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

## Estrutura

```
Painel 2.0/
├── backend/          # FastAPI + Python
├── frontend/         # React + TypeScript
├── docker-compose.yml
├── .env.example
└── CLAUDE.md         # Plano de desenvolvimento
```

## APIs Utilizadas (Free Tier)

| API | Uso |
|---|---|
| Binance Public | Preço, OHLCV, OI, LSR, Funding |
| CoinGecko Demo | Dominância BTC, categorias |
| Regime API | Classificação regime BTC/ETH |
| CoinyBubble | Fear & Greed Index |
| CCXT | Abstração multi-exchange |

## Licença

Uso pessoal.
