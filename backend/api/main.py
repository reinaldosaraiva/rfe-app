"""FastAPI REST API for RFE - Regulatory Feature Extractor.

Provides endpoints to:
- Upload regulatory documents (PDF)
- Execute extraction pipeline
- Query and search obligations
- View generated artifacts
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .routes import documents_router, pipeline_router, obligations_router

# Data directory
DATA_DIR = Path(__file__).parent.parent.parent / "data"

app = FastAPI(
    title="RFE - Regulatory Feature Extractor API",
    description="""
    API para extração de obrigações legais de documentos regulatórios brasileiros.

    ## Features

    - **Documents**: Upload de PDFs regulatórios (leis, decretos, portarias)
    - **Pipeline**: Execução do pipeline de extração (ingestão → extração → validação → geração)
    - **Obligations**: Consulta e busca de obrigações extraídas

    ## Jurisdições Suportadas

    - Federal (Lei Federal, MP, IN, Portaria Ministerial)
    - Estadual (Lei Estadual, Decreto Governador)
    - Municipal (Lei Municipal, Decreto Prefeito)

    ## Domínios Suportados

    - licitacoes, tributario, trabalhista, ambiental, saude, financeiro,
      previdenciario, educacao, urbanistico, geral
    """,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS - allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Next.js dev
        "http://localhost:8501",  # Streamlit
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8501",
        "*",  # Remove in production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents_router)
app.include_router(pipeline_router)
app.include_router(obligations_router)


# Health check
@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "RFE API",
        "version": "2.0.0",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "documents": "/api/v1/documents",
            "pipeline": "/api/v1/pipeline",
            "obligations": "/api/v1/obligations",
        },
    }


@app.get("/health", tags=["Health"])
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "data_dir": str(DATA_DIR),
        "data_dir_exists": DATA_DIR.exists(),
    }


# Metadata endpoints
@app.get("/api/v1/jurisdictions", tags=["Metadata"])
async def get_jurisdictions():
    """Get available jurisdictions."""
    return {
        "jurisdictions": [
            {
                "id": "federal",
                "name": "Federal",
                "description": "Legislação da União (aplica-se a todo território nacional)",
            },
            {
                "id": "estadual",
                "name": "Estadual",
                "description": "Legislação do Estado (aplica-se ao território do estado)",
            },
            {
                "id": "municipal",
                "name": "Municipal",
                "description": "Legislação do Município (aplica-se ao território municipal)",
            },
        ]
    }


@app.get("/api/v1/domains", tags=["Metadata"])
async def get_domains():
    """Get available regulatory domains."""
    return {
        "domains": [
            {"id": "licitacoes", "name": "Licitações e Contratos", "target": "Compras públicas"},
            {"id": "tributario", "name": "Direito Tributário", "target": "Gestão fiscal"},
            {"id": "trabalhista", "name": "Direito do Trabalho", "target": "RH"},
            {"id": "ambiental", "name": "Direito Ambiental", "target": "Licenciamento"},
            {"id": "saude", "name": "Regulação Sanitária", "target": "Saúde"},
            {"id": "financeiro", "name": "Regulação Financeira", "target": "Contábil"},
            {"id": "previdenciario", "name": "Direito Previdenciário", "target": "INSS"},
            {"id": "educacao", "name": "Direito Educacional", "target": "Escolas"},
            {"id": "urbanistico", "name": "Direito Urbanístico", "target": "Obras"},
            {"id": "geral", "name": "Regulação Geral", "target": "Qualquer sistema"},
        ]
    }
