# RFE Dashboard

**Regulatory Feature Extractor** - Sistema web para upload de documentos regulatorios (PDFs) e extracao automatica de obrigacoes legais usando Multi-Agent RAG.

## Visao Geral

O RFE Dashboard permite que stakeholders facam upload de documentos regulatorios brasileiros e acompanhem o processo de extracao de obrigacoes legais, visualizando os artefatos gerados (User Stories, Test Cases, Business Rules).

## Stack Tecnologico

### Backend
- **FastAPI** - API REST async
- **Qdrant** - Vector database para embeddings
- **Claude Opus 4.5** - LLM com Extended Thinking
- **Sentence Transformers** - Embeddings
- **HyDE + Hybrid Search** - Retrieval avancado

### Frontend
- **Next.js 15** - React framework com App Router
- **shadcn/ui** - Componentes UI
- **Tailwind CSS** - Styling
- **React Query** - State management e caching

## Quick Start

### Requisitos
- Python 3.11+
- Node.js 20+
- Docker e Docker Compose (opcional)

### Desenvolvimento Local

1. Clone o repositorio:
```bash
git clone https://github.com/reinaldosaraiva/rfe-app.git
cd rfe-app
```

2. Configure as variaveis de ambiente:
```bash
cp .env.example .env
# Edite .env com sua ANTHROPIC_API_KEY
```

3. Inicie o backend:
```bash
# Instale dependencias
uv sync

# Inicie Qdrant (Docker)
docker run -p 6333:6333 qdrant/qdrant

# Inicie o backend
uv run uvicorn backend.api.main:app --port 8080 --reload
```

4. Inicie o frontend:
```bash
cd frontend
npm install
npm run dev
```

5. Acesse:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8080
- API Docs: http://localhost:8080/docs

### Docker Compose

```bash
# Configure .env
cp .env.example .env

# Inicie todos os servicos
docker-compose up -d

# Acesse http://localhost:3000
```

## Estrutura do Projeto

```
rfe-app/
├── backend/                 # Backend Python/FastAPI
│   ├── api/                 # Endpoints REST
│   ├── agents/              # Multi-agent system
│   ├── retrieval/           # HyDE, embeddings, search
│   ├── generators/          # User stories, test cases
│   └── storage/             # Qdrant, SQLite
├── frontend/                # Frontend Next.js
│   ├── app/                 # Pages (App Router)
│   ├── components/          # React components
│   └── lib/                 # API client, hooks, types
├── scripts/                 # Utility scripts
├── data/                    # PDFs, collections, artifacts
├── docker-compose.yml       # Docker setup
└── pyproject.toml           # Python dependencies
```

## Funcionalidades

- [x] Upload de PDFs regulatorios (drag & drop)
- [x] Selecao de jurisdicao (federal/estadual/municipal)
- [x] Acompanhamento em tempo real do pipeline
- [x] Visualizacao de obrigacoes extraidas
- [x] Filtros e busca de obrigacoes
- [ ] Download de artefatos (em desenvolvimento)
- [ ] Autenticacao de usuarios

## API Endpoints

### Documents
- `POST /api/v1/documents/upload` - Upload PDF
- `GET /api/v1/documents/` - Listar documentos
- `GET /api/v1/documents/{id}` - Detalhes do documento

### Pipeline
- `POST /api/v1/pipeline/start` - Iniciar pipeline
- `GET /api/v1/pipeline/jobs` - Listar jobs
- `GET /api/v1/pipeline/jobs/{id}` - Status do job

### Obligations
- `GET /api/v1/obligations/` - Listar obrigacoes
- `GET /api/v1/obligations/search?q=` - Busca textual
- `GET /api/v1/obligations/stats` - Estatisticas

## Licenca

MIT
