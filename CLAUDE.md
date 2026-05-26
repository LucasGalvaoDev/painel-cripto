# Painel 2.0 — Plano de Desenvolvimento

> **⚠️ LEIA ESTE ARQUIVO INTEIRO ANTES DE QUALQUER TAREFA DE CÓDIGO.**
> Este documento é a fonte da verdade do projeto. Atualize-o a cada conclusão (mude `[ ]` para `[X]`).

---

## 📌 Status Atual

- **Fase atual:** `Fase 11 — Mobile App`
- **Última atualização:** 2026-05-22
- **Próximo passo:** Rodar `npm install && npx expo start` na pasta `mobile/`, editar `src/config.ts` com IP local, testar no Expo Go

---

## 🎯 Visão Geral

Painel de análise de criptomoedas em tempo real, inspirado em ferramentas como Coinglass e altFINS, mas 100% gratuito e personalizado. Combina dados de mercado (preços, OI, funding, LSR), indicadores técnicos calculados localmente, e lógica proprietária de scoring/classificação de fases de mercado.

**Telas principais (referência: screenshots originais):**
1. **Mapa dos Tubarões** — regime, dominância, liquidações, anomalias de volume
2. **Gatilho Tático** — top Long / Short / Lateral / Sentimentum com scores
3. **Tabela de Ativos** — Overview / Setups Long / Setups Short com RSI multi-timeframe
4. **Força Relativa vs BTC** — pares mais fortes contra Bitcoin

---

## 🛠️ Stack Tecnológica

### Backend (Python)
- **Python 3.11+** (type hints obrigatórios)
- **FastAPI** — REST + WebSocket server
- **CCXT** (lib) — abstração unificada de 108 exchanges
- **pandas + numpy** — manipulação de dados
- **pandas-ta** — indicadores técnicos (RSI, EMA, BB, ATR, etc.)
- **websockets** — conexões WebSocket com exchanges
- **httpx** — HTTP async para APIs externas
- **redis-py (async)** — cliente Redis
- **loguru** — logs estruturados
- **uvicorn** — servidor ASGI
- **pydantic v2** — validação de schemas

### Frontend (Web)
- **React 18+** com **TypeScript** (strict mode)
- **Vite** — build tool
- **TailwindCSS** — estilização
- **TradingView Lightweight Charts** — gráficos de preço
- **Recharts** — gráficos auxiliares
- **Zustand** — gerenciamento de estado
- **TanStack Query** — fetching e cache de dados
- **lucide-react** — ícones

### Infraestrutura
- **Docker + docker-compose** — orquestração local
- **Redis** — cache em memória
- **PostgreSQL** (opcional, Fase 9) — histórico e anotações

### Mobile (Fase 11 — Futuro)
- **React Native + Expo** — iOS + Android (reusa lógica TS do frontend)
- **NativeWind** — Tailwind para React Native
- **React Navigation** — roteamento mobile
- **Expo Notifications** — push notifications
- **EAS Build** — builds automatizados na nuvem

---

## 🌐 APIs Externas (todas Free Tier)

| API | Uso | Auth | Rate Limit | Prioridade |
|---|---|---|---|---|
| **Binance Public** (Spot + Futures) | Preço, OHLCV, OI, LSR, FR | ❌ Sem key | 2400 weight/min | Crítico |
| **CCXT** (lib local) | Abstração multi-exchange | ❌ | — | Crítico |
| **CoinGecko Demo** | Dominância BTC, categorias | ✅ Key free | 30 req/min | Alto |
| **Regime API** (getregime.com) | Regime BTC+ETH pronto | ✅ Key free | 500/dia | Alto |
| **CoinyBubble** | Fear & Greed live | ❌ Sem key | Sem limite estrito | Médio |
| **CFGI.io** | F&G por token (50+) | ✅ Key free | A confirmar | Médio |
| **Sharpe Terminal** | Derivativos multi-exchange | ✅ Key free | 10K/mês | Baixo |
| **Alternative.me** | Backup F&G | ❌ | Sem limite | Fallback |

---

## ⏱️ Frequências de Atualização (RÍGIDO)

> **Regra de ouro:** NUNCA fazer polling REST para dados que existem via WebSocket.

| Dado | Modo | Frequência | Fonte |
|---|---|---|---|
| Preço ao vivo | WebSocket | Real-time (~ms) | Binance |
| Klines / OHLCV | WebSocket | Ao fechar vela | Binance |
| RSI (todos TFs) | Cálculo local | Junto com kline | pandas-ta |
| Open Interest | REST polling | 1 minuto | Binance Futures |
| Long/Short Ratio | REST polling | 1 minuto | Binance Futures |
| Funding Rate | REST polling | 1 minuto | Binance Futures |
| Volume anomalia | Cálculo local | A cada vela 15m | Local |
| Score / Fase / Playbook | Cálculo local | 1 minuto | Local |
| Força Relativa vs BTC | Cálculo local | 1 minuto | Local |
| Regime (BTC/ETH) | REST polling | 15 minutos | Regime API |
| Fear & Greed | REST polling | 5 minutos | CoinyBubble |
| Dominância BTC | REST polling | 10 minutos | CoinGecko |
| Rotação setorial | REST polling | 15 minutos | CoinGecko |

---

## 🏗️ Arquitetura

```
┌──────────────────────────────────────────────────────────────┐
│                     Frontend (React + Vite)                   │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐         │
│  │ Mapa    │ │ Gatilho  │ │ Tabela   │ │ Força    │         │
│  │ Tubarões│ │ Tático   │ │ Ativos   │ │ Relativa │         │
│  └────┬────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘         │
│       └───────────┴────────────┴────────────┘                │
│                  ↕ WebSocket + REST (JSON)                   │
└────────────────────────┬─────────────────────────────────────┘
                         │
┌────────────────────────┼─────────────────────────────────────┐
│              FastAPI Backend (Python async)                   │
│  ┌──────────────────────────────────────────────────────┐   │
│  │       API Layer (REST endpoints + WebSocket hub)     │   │
│  └──────────────────────────────────────────────────────┘   │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌─────────┐  │
│  │ Indicators │ │ Score      │ │ Phase      │ │ Cache   │  │
│  │ (TA)       │ │ Engine     │ │ Detector   │ │ (Redis) │  │
│  └────────────┘ └────────────┘ └────────────┘ └─────────┘  │
│  ┌──────────────────────────────────────────────────────┐   │
│  │              Collectors (async workers)              │   │
│  │  BinanceWS │ BinanceREST │ CoinGecko │ Regime │ F&G  │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
                         │
                  ┌──────┴──────┐
                  │    Redis    │
                  └─────────────┘
```

---

## 📁 Estrutura de Diretórios

```
Painel 2.0/
├── CLAUDE.md                    ← este arquivo
├── README.md
├── .env.example
├── docker-compose.yml
│
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py              ← entrypoint FastAPI
│   │   ├── config.py            ← settings via pydantic
│   │   ├── api/
│   │   │   ├── routes.py        ← endpoints REST
│   │   │   └── websocket.py     ← hub WebSocket p/ frontend
│   │   ├── collectors/
│   │   │   ├── binance_ws.py    ← stream preço/klines
│   │   │   ├── binance_rest.py  ← polling OI/LSR/FR
│   │   │   ├── coingecko.py
│   │   │   ├── regime.py
│   │   │   └── sentiment.py     ← F&G
│   │   ├── indicators/
│   │   │   ├── ta.py            ← RSI, EMA, BB, ATR
│   │   │   ├── squeeze.py       ← TTM Squeeze
│   │   │   └── volume.py        ← anomalias
│   │   ├── score/
│   │   │   ├── engine.py        ← cálculo Score 0-100
│   │   │   ├── phase.py         ← Wyckoff (Range/Acc/Dist)
│   │   │   ├── playbook.py      ← FADE_LOW etc.
│   │   │   └── relative.py      ← força vs BTC
│   │   ├── models/
│   │   │   └── schemas.py       ← pydantic models
│   │   └── cache/
│   │       └── redis_client.py
│   └── tests/
│
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── Dockerfile
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   ├── cards/
│   │   │   └── tables/
│   │   ├── pages/
│   │   │   ├── MapaTubaroes.tsx
│   │   │   ├── GatilhoTatico.tsx
│   │   │   ├── TabelaAtivos.tsx
│   │   │   └── ForcaRelativa.tsx
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts
│   │   │   └── useMarketData.ts
│   │   ├── store/
│   │   │   └── marketStore.ts
│   │   └── api/
│   │       └── client.ts
│   └── public/
│
└── docs/
    └── (notas e referências)
```

---

## 📋 Fases de Desenvolvimento

### Fase 0 — Setup do Projeto
- [X] Criar estrutura de diretórios
- [X] Inicializar git (`.gitignore` para Python + Node)
- [X] `pyproject.toml` do backend com dependências
- [X] `package.json` do frontend (Vite + React + TS)
- [X] `docker-compose.yml` com Redis
- [X] `.env.example` com chaves necessárias
- [X] `README.md` inicial com instruções de setup
- [X] Pré-commit hooks (Ruff + ESLint) — `.pre-commit-config.yaml` criado

### Fase 1 — Coleta de Dados (Binance)
- [X] Cliente CCXT instanciado e testado — `binance_rest.py` usa `ccxt.async_support.binanceusdm`
- [X] WebSocket de trades para watchlist de ativos — `binance_ws.py` com `@miniTicker`
- [X] WebSocket de klines (15m, 30m, 1h, 2h, 4h, 1d) — stream combinado Binance Futures
- [X] REST Open Interest (`/fapi/v1/openInterest`)
- [X] REST Long/Short Ratio (`/futures/data/globalLongShortAccountRatio`)
- [X] REST Funding Rate (`/fapi/v1/premiumIndex`)
- [X] Worker assíncrono que orquestra polling de 1min — `run_rest_collector` + `run_ws_collector`
- [X] Cache Redis com TTL apropriado por endpoint — `cache/redis_client.py` (TTL 90s)
- [X] Reconnect logic no WebSocket — backoff exponencial até 60s
- [X] Testes unitários básicos — `tests/test_collectors.py` (8 testes)

### Fase 2 — Indicadores Técnicos
- [X] RSI multi-timeframe (15m, 30m, 1h, 2h, 4h, 1d)
- [X] EMA 21 / 50 / 200
- [X] Bollinger Bands (período 20, desvio 2)
- [X] ATR (volatilidade, período 14)
- [X] Keltner Channels (para Squeeze)
- [X] TTM Squeeze (BB dentro de Keltner = ON)
- [X] Volume SMA + detecção de anomalia (`vol_atual / SMA(14)`)
- [X] Range detection (highs/lows últimas N velas) + zone NearLow/NearMid/NearHigh
- [X] Testes com dados sintéticos controlados (28 testes)

### Fase 3 — Métricas Derivadas (Lógica Proprietária)
- [X] **BTC Trend** (UP/DOWN): EMA 21 vs 50 vs preço — `score/context.py`
- [X] **Regime local**: composição BTC trend + ATR (dominância na Fase 4) — `score/context.py`
- [X] **Fase Wyckoff**:
  - [X] RANGE: BB width < threshold + volume decrescente — `score/phase.py`
  - [X] ACCUMULATION_HINT: range próximo da mínima histórica — `score/phase.py`
  - [X] DISTRIBUTION_HINT: range próximo da máxima histórica — `score/phase.py`
- [X] **Contexto** (BULL/BEAR + SQUEEZE): EMA + TTM Squeeze — `score/context.py`
- [X] **Zona**: NearLow (<30%) / NearMid / NearHigh (>70%) — herdado do `indicators/ta.py`
- [X] **Playbook**:
  - [X] FADE_LOW: zona=NearLow + contexto=BULL + score>=70 — `score/engine.py`
  - [X] FADE_HIGH: zona=NearHigh + contexto=BEAR + score>=70 — `score/engine.py`
- [X] **Score 0-100** ponderado (pesos a calibrar):
  - RSI: 25%
  - Delta OI: 20%
  - LSR: 15%
  - Funding: 15%
  - Força vs BTC: 25%
- [X] **Força Relativa vs BTC** por timeframe — `score/engine.py`
- [X] **Quality score** (0/80/100) para setups de range — `score/phase.py`
- [X] Testes: 55 testes, todos passando — `tests/test_score.py`

### Fase 4 — APIs Externas
- [X] Collector CoinGecko (dominância + categorias) — `collectors/coingecko.py`
- [X] Collector Regime API (regime BTC + ETH com confidence) — `collectors/regime.py`
- [X] Collector CoinyBubble (F&G global) + fallback Alternative.me — `collectors/sentiment.py`
- [X] Collector Sharpe Terminal (OI agregado + liquidações multi-exchange) — `collectors/sharpe.py`
- [X] Rate limit guard (parar em 80% do limite) — `cache/rate_limit.py`
- [X] Fallback automático se API offline (sentiment: CoinyBubble → Alternative.me)
- [X] Configuração de chaves via `.env` — `COINGECKO_API_KEY`, `REGIME_API_KEY`
- [X] Testes: 21 testes mockados (sem dependência de rede) — `tests/test_external_collectors.py`

### Fase 5 — Backend API (FastAPI)
- [X] `GET /api/market/overview` — dados Mapa dos Tubarões — `api/routes.py`
- [X] `GET /api/gatilho/long` — top Long (score ≥ 70)
- [X] `GET /api/gatilho/short` — top Short (score ≤ 40)
- [X] `GET /api/gatilho/lateral` — Mercado Lateral (fase RANGE/ACC/DIST)
- [X] `GET /api/assets` — tabela completa de ativos
- [X] `GET /api/forca-relativa` — força vs BTC
- [X] `WebSocket /ws/live` — tickers a cada 2s, scores a cada 30s — `api/websocket.py`
- [X] Documentação OpenAPI automática (FastAPI nativo em `/docs`)
- [X] Healthcheck `/health` — inclui sentiment, regime, dominância
- [X] CORS configurado p/ frontend (localhost:5173 e :4173)
- [X] Snapshot builder centralizado — `score/snapshot.py`
- [X] Testes: 14 testes — `tests/test_api.py`

### Fase 6 — Frontend Setup
- [X] Vite + React + TypeScript projeto criado
- [X] TailwindCSS configurado com tema dark
- [X] Paleta de cores que casa com screenshots (vermelho/verde/dourado/azul)
- [X] Layout base (sidebar/header/main) — `components/layout/Layout.tsx`
- [X] React Router para navegação entre telas — `react-router-dom` v6
- [X] Zustand store para market data — `store/marketStore.ts`
- [X] Hook `useWebSocket` para conexão com backend — `hooks/useWebSocket.ts` (backoff exponencial)
- [X] Cliente HTTP com TanStack Query — `api/client.ts` + `hooks/useMarketData.ts`
- [X] Error boundary global — `components/ErrorBoundary.tsx`
- [X] Loading states padronizados — `components/ui/Spinner.tsx`

### Fase 7 — Frontend Telas
- [X] **Tela Mapa dos Tubarões**:
  - [X] Card Regime (RISK-ON/OFF) + indicadores — `pages/MapaTubaroes.tsx`
  - [X] Card BTC Trend / Preço / Dominância / Rotação — sparkline + trend + regime + sectores
  - [X] Liquidações BTC/ETH com breakdown por exchange
  - [X] Tabela de Anomalias de Volume
- [X] **Tela Gatilho Tático**:
  - [X] Tabs Long / Short / Lateral / Sentimentum — `pages/GatilhoTatico.tsx`
  - [X] Tabela com Score, Avaliação (thumbs), Diário, Fase, Contexto
  - [X] Coluna "Mercado Lateral" com Quality, Largura BB, Zona, Playbook
- [X] **Tela Tabela de Ativos**:
  - [X] Tabs Overview / Setups Long / Setups Short — `pages/TabelaAtivos.tsx`
  - [X] Colunas: 24h%, OI (B), L/S Ratio, RSI multi-TF
  - [X] Search bar
  - [X] Ordenação por colunas (click no header)
- [X] **Tela Força Relativa vs BTC**:
  - [X] Seletor de timeframe — `pages/ForcaRelativa.tsx`
  - [X] Tabela com Δ vs BTC, RSI, Funding, Vol×, Sparkline
- [X] **Componentes compartilhados**:
  - [X] Botão "Operar Ativo" (modal com link Binance) — `components/ui/OperarAtivo.tsx`
  - [X] Botões thumbs up/down (avaliação localStorage) — `components/ui/ThumbsRating.tsx`
  - [X] Campo "Diário" (anotação localStorage) — `components/ui/DiaryField.tsx`
  - [X] Mini gráfico (sparkline Recharts) — `components/ui/Sparkline.tsx`
- [X] **Backend:** endpoint `/api/sparkline/{symbol}`, `bb_width` e `vol_ratio` no snapshot

### Fase 8 — Otimização
- [X] Cache Redis em queries pesadas — `_snapshots(tf)` e `overview` cacheados com TTL 30s/15s
- [X] Connection pooling httpx — `httpx.Limits` explícito em todos os 4 collectors
- [X] WebSocket reconnect com backoff exponencial — já implementado em `hooks/useWebSocket.ts`
- [X] Rate limit guard global — já implementado individualmente por collector em `cache/rate_limit.py`
- [X] Lazy loading no frontend (React.lazy) — já implementado em `App.tsx`
- [X] Code splitting por rota — Vite gera chunk por página automaticamente
- [X] Memoização de componentes pesados — `React.memo` em `AssetRow` (TabelaAtivos)
- [X] Virtual scrolling em tabelas grandes — paginação PAGE_SIZE=50 com "Mostrar mais"
- [X] Bundle size analysis — Recharts (371KB) substituído por SVG puro (0.78KB)

### Fase 9 — Persistência (Opcional)
- [ ] PostgreSQL adicionado ao docker-compose
- [ ] SQLAlchemy + Alembic configurados
- [ ] Migrations iniciais
- [ ] Tabelas: `assets`, `scores_history`, `notes`, `ratings`, `regime_history`
- [ ] Endpoints CRUD para anotações e avaliações
- [ ] Endpoint de query histórica

### Fase 10 — Deploy
- [X] Dockerfile backend otimizado (multi-stage) — `uv pip compile` + venv isolada, sem `[dev]`
- [X] Dockerfile frontend (build estático servido por nginx) — `npm run build` + `nginx:alpine`
- [X] docker-compose de produção — `docker-compose.prod.yml` separado do dev
- [X] Nginx reverse proxy + SSL — `nginx/nginx.conf` com HTTP→HTTPS redirect, proxy WS, Let's Encrypt
- [X] Variáveis de ambiente em produção — `REDIS_PASSWORD`, `DOMAIN` no `.env.example`
- [X] Healthcheck + restart policy — backend (`urllib.request`), Redis (`redis-cli ping`), `restart: unless-stopped`
- [X] Logs persistentes — `json-file` driver, 50 MB / 3 arquivos por serviço
- [ ] Backup automatizado (sem PostgreSQL — não aplicável nesta fase)

### Fase 11 — Mobile App (iOS + Android)

**Estratégia recomendada:** **React Native + Expo** — reaproveita ~80% da lógica do frontend web (TypeScript, hooks, store Zustand, queries TanStack). Backend FastAPI fica intacto: o mobile consome os mesmos endpoints REST e WebSocket.

#### 11.1 — Setup Mobile
- [X] Inicializar projeto Expo com TypeScript template — `mobile/` criado com Expo SDK 51
- [ ] Configurar EAS Build (Expo Application Services) para builds iOS/Android
- [X] Estrutura `mobile/` paralela a `backend/` e `frontend/`
- [X] Compartilhar tipos TypeScript entre `frontend/` e `mobile/` — `mobile/src/types/market.ts`
- [X] NativeWind (Tailwind para React Native) configurado — `tailwind.config.js` + `babel.config.js`
- [X] React Navigation v6 (Bottom Tabs) — `RootNavigator.tsx`

#### 11.2 — Tema e UI
- [X] Paleta de cores idêntica ao web — `tailwind.config.js` com mesmas cores do frontend
- [ ] Fontes (Inter ou system fonts otimizadas para mobile)
- [X] Componentes base reutilizáveis — `Badge`, `ScoreBar`, `ConnectionDot`
- [X] Ícones com `@expo/vector-icons` (Ionicons)
- [ ] Splash screen e ícone do app
- [X] Suporte a safe areas (notch / status bar) — `SafeAreaProvider` + `SafeAreaView`

#### 11.3 — Telas Mobile
- [ ] Tela Mapa dos Tubarões (adaptada vertical)
- [X] Tela Gatilho Tático (cards verticais ao invés de tabela) — TfSelector + tabs Long/Short/Lateral + FlatList
- [ ] Tela Tabela de Ativos (scroll horizontal para colunas RSI multi-TF)
- [ ] Tela Força Relativa vs BTC
- [X] Bottom tabs entre telas principais
- [X] Pull-to-refresh em todas listas
- [ ] Skeleton loaders durante carregamento

#### 11.4 — Conectividade
- [ ] Cliente API reusável (mesma base do web)
- [ ] WebSocket nativo com reconnect automático
- [ ] Detecção de conectividade (NetInfo)
- [ ] Modo offline com cache local (AsyncStorage)
- [ ] Retry com backoff em falhas de rede
- [ ] Indicador visual de conexão (verde/amarelo/vermelho)

#### 11.5 — Gráficos Mobile
- [ ] `react-native-wagmi-charts` para gráficos de preço
- [ ] Sparklines nos cards de ativos
- [ ] Gestos de zoom/pan nos gráficos
- [ ] Heatmap de liquidações adaptado

#### 11.6 — Notificações Push
- [ ] Configurar Expo Notifications
- [ ] Backend: endpoint para registrar device tokens
- [ ] Backend: worker que dispara push em eventos:
  - [ ] Anomalia de volume (>500x)
  - [ ] Score >85 em ativo favorito
  - [ ] Mudança de regime (RISK-ON ↔ RISK-OFF)
  - [ ] Liquidação > limite configurado
- [ ] Tela de configuração de alertas no app
- [ ] Silent push para atualizar widget em background

#### 11.7 — Recursos Nativos
- [ ] Biometria (Face ID / fingerprint) para abrir o app (opcional)
- [ ] Compartilhamento de setup (deep link → web)
- [ ] Widget iOS / Android com top movers (opcional, avançado)
- [ ] Haptic feedback em ações importantes
- [ ] Modo paisagem para tabela de ativos

#### 11.8 — Performance
- [ ] FlashList (Shopify) ao invés de FlatList para tabelas grandes
- [ ] Memoização agressiva (`React.memo`, `useMemo`)
- [ ] Lazy loading de telas pesadas
- [ ] Otimização de re-renders no WebSocket (debounce 100ms)
- [ ] Hermes engine ativado

#### 11.9 — Publicação
- [ ] Conta Apple Developer ($99/ano) — para iOS
- [ ] Conta Google Play Console ($25 único) — para Android
- [ ] Configurar app.config.ts com bundle IDs
- [ ] Screenshots para as stores (5 por orientação por dispositivo)
- [ ] Políticas de privacidade e termos de uso
- [ ] Build de produção via EAS
- [ ] Submissão para Apple App Store
- [ ] Submissão para Google Play Store
- [ ] OTA updates configurados (atualizações sem nova build na store)

#### 11.10 — Considerações Importantes
- **Não duplicar lógica:** indicadores e score continuam no backend. App é apenas visualização.
- **Reuso do tipo de dados:** criar pacote `shared/types/` com interfaces TS compartilhadas entre web e mobile.
- **Rate limit ≠ problema mobile:** todos os dados continuam vindo do nosso backend, não direto das exchanges.
- **WebSocket persistente:** cuidar do battery drain — fechar WS quando app em background.
- **Custo total mobile:** $99/ano (Apple) + $25 único (Google) + Expo grátis. EAS Build gratuito até 30 builds/mês.

---

## 📐 Convenções de Código

### Backend (Python)
- Type hints obrigatórios em funções públicas
- `async def` por padrão para I/O
- Formatação: **Ruff** (substitui Black + isort + Flake8)
- Logs com **loguru**, nunca `print`
- Exceções específicas, nunca `except:` ou `except Exception:` genérico
- Pydantic models para qualquer dado entre fronteiras
- Constants em UPPER_SNAKE_CASE em `config.py`

### Frontend (TypeScript)
- TypeScript **strict mode**
- ESLint + Prettier
- Componentes funcionais com hooks (zero class components)
- PascalCase para componentes, camelCase para hooks/funções
- Custom hooks para lógica reutilizável (`use*`)
- Tailwind utility classes (evitar CSS custom)
- Sem `any` — usar `unknown` + narrow

### Git
- Commits em português ou inglês (consistente)
- Formato: `tipo(escopo): descrição` (feat/fix/refactor/docs/chore)
- Nunca commitar `.env`, chaves, ou `node_modules`

---

## 🚨 Regras de Negócio Importantes

### Sobre Rate Limits
- **NUNCA** ultrapassar 80% de qualquer rate limit
- **SEMPRE** cachear no Redis antes de aceitar nova chamada
- **NUNCA** fazer polling REST para dados que existem via WebSocket
- Se uma API externa cair, usar fallback ou último valor cacheado

### Sobre Pesos do Score
Pesos default (calibrar via observação ao longo do uso):
- RSI: 25%
- ΔOI: 20%
- LSR: 15%
- Funding Rate: 15%
- Força vs BTC: 25%

### Sobre Detecção de Fase (Wyckoff Simplificado)
- **RANGE**: `bb_width < 0.05` E `volume_atual < SMA(volume, 14)`
- **ACCUMULATION_HINT**: RANGE + posição atual em <20% do range histórico de 90 dias
- **DISTRIBUTION_HINT**: RANGE + posição atual em >80% do range histórico de 90 dias

### Sobre Playbook
- **FADE_LOW**: `zona=NearLow` + `contexto=BULL` + `score>=70`
- **FADE_HIGH**: `zona=NearHigh` + `contexto=BEAR` + `score>=70`
- Playbook só aparece com `quality >= 80`

### Sobre Regime
- Para BTC/ETH: usar Regime API
- Para outros ativos: calcular regime local com mesma lógica composta

---

## 🤖 Instruções Para Claude

### ANTES de qualquer tarefa de código:
1. **Ler este arquivo CLAUDE.md inteiro**
2. Identificar em qual fase estamos (campo "Status Atual" no topo)
3. Verificar checkboxes pendentes da fase atual
4. **Confirmar com o usuário** antes de pular fases ou mudar prioridades
5. Marcar `[X]` imediatamente após completar cada item

### AO atualizar este arquivo:
- Mude `[ ]` para `[X]` quando completar
- Atualize "Status Atual" no topo (fase + data + próximo passo)
- Se descobrir nova restrição, adicionar em "Regras de Negócio"
- Se mudar tecnologia, atualizar "Stack Tecnológica"
- **NÃO** remover itens completados (manter histórico de progresso)

### NUNCA fazer sem autorização explícita:
- ❌ Pagar por APIs (qualquer plano que não seja free tier)
- ❌ Adicionar dependências fora da Stack Tecnológica
- ❌ Mudar arquitetura sem discussão
- ❌ Pular fases sem consultar
- ❌ Commitar credenciais (.env, chaves)
- ❌ Fazer polling REST se WebSocket está disponível

### SEMPRE:
- ✅ Manter código com type hints (Python) e tipos estritos (TS)
- ✅ Adicionar logs em operações importantes
- ✅ Cachear dados externos no Redis
- ✅ Tratar reconexão de WebSocket
- ✅ Atualizar este arquivo ao completar tarefas

---

## 📚 Referências

- Screenshots originais do painel-inspiração (Coinglass-like)
- Binance API docs: https://binance-docs.github.io/apidocs/
- CCXT docs: https://docs.ccxt.com/
- CoinGecko API: https://www.coingecko.com/api/documentation
- Regime API: https://getregime.com/
- CoinyBubble: https://coinybubble.com/
- pandas-ta: https://github.com/twopirllc/pandas-ta
- TradingView Lightweight Charts: https://tradingview.github.io/lightweight-charts/

---

**Última atualização deste documento:** 2026-05-21
