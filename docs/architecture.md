# AGX Architecture

## System Overview

AGX is an AI-powered vehicle marketplace platform with a microservice-ready architecture featuring intelligent agents for buying and selling vehicles.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        Client Layer                          │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │              Next.js 15 Frontend (React)                │ │
│  │  Buy Agent UI  │  Sell Agent UI  │  Dashboard  │  Auth  │ │
│  └─────────────────────────────────────────────────────────┘ │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP/WebSocket
┌──────────────────────────▼──────────────────────────────────┐
│                     API Gateway (Nginx)                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                    FastAPI Backend                            │
│  ┌────────────┐  ┌────────────┐  ┌────────────────────────┐ │
│  │  API v1    │  │ WebSocket  │  │   Agent Orchestrator   │ │
│  │  Routes    │  │  Handler   │  │  ┌────────┬─────────┐  │ │
│  └────────────┘  └────────────┘  │  │ Buy Ag │ Sell Ag │  │ │
│                                   │  └────────┴─────────┘  │ │
│  ┌───────────────────────────────┘                         │ │
│  │  Services: LLM Client │ Cache │ Auth │ Telemetry        │ │
│  └─────────────────────────────────────────────────────────┘ │
└──┬──────────────┬──────────────┬───────────────────────────┬──┘
   │              │              │                           │
┌──▼───┐    ┌─────▼────┐  ┌─────▼──────┐  ┌────────────────┐│
│Postgr│    │  Redis   │  │vLLM Server │  │  Celery Worker ││
│ESQL  │    │  Cache   │  │(Inference) │  │  (Background)  ││
└──────┘    └──────────┘  └────────────┘  └────────────────┘│
                                                              │
┌─────────────────────────────────────────────────────────────┐
│                    Observability Stack                       │
│  Prometheus │ Grafana │ Loki │ Sentry │ OpenTelemetry       │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### Frontend (Next.js 15)
- App Router with TypeScript
- Zustand for client state
- React Query for server state
- TailwindCSS + Shadcn UI
- Real-time chat via WebSocket

### Backend (FastAPI)
- Modular API with v1 routing
- Pydantic v2 schemas for validation
- SQLAlchemy async ORM with PostgreSQL
- Redis caching layer
- Celery for async tasks
- JWT authentication
- Rate limiting

### AI Layer (vLLM)
- OpenAI-compatible API
- Streaming responses
- Supports Llama 3 / Qwen models

### Data Flow
1. User interacts via WebSocket (real-time) or REST API
2. Request flows through telemetry middleware
3. Agent Orchestrator routes to appropriate agent
4. Agents use LLM + database tools for context
5. Streaming responses via WebSocket
6. All actions logged and metered

## Multi-Agent Architecture

Current agents:
- **Buy Agent**: Conversational vehicle search & recommendations
- **Sell Agent**: Listing generation & optimization

Future agents (modular design):
- Price Predictor
- Fraud Detection
- Image Inspection
- Recommendation Engine
- Dealer Assistant
