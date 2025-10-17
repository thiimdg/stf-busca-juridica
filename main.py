#!/usr/bin/env python3
"""
Microserviço de Embeddings para Busca Jurídica STF
Gera embeddings BM25 (sparse) e ColBERT (multivector) via FastEmbed
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from fastembed import SparseTextEmbedding, LateInteractionTextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.models import SparseVector, Prefetch, FusionQuery, Fusion
from dotenv import load_dotenv
import openai
import logging
import os

# Carregar variáveis de ambiente do arquivo .env
load_dotenv()

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Criar app FastAPI
app = FastAPI(
    title="STF Embedding Service",
    description="Microserviço para geração de embeddings BM25 e ColBERT",
    version="1.0.0"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especifique domínios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Carregar modelos (apenas uma vez na inicialização)
logger.info("Carregando modelos FastEmbed...")

try:
    bm25_model = SparseTextEmbedding(model_name="Qdrant/bm25")
    logger.info("✓ Modelo BM25 carregado")
except Exception as e:
    logger.error(f"Erro ao carregar BM25: {e}")
    bm25_model = None

try:
    colbert_model = LateInteractionTextEmbedding(model_name="colbert-ir/colbertv2.0")
    logger.info("✓ Modelo ColBERT carregado")
except Exception as e:
    logger.error(f"Erro ao carregar ColBERT: {e}")
    colbert_model = None

logger.info("Modelos carregados com sucesso!")

# Inicializar clientes (Qdrant e OpenAI)
QDRANT_URL = os.getenv('QDRANT_URL', '')
QDRANT_API_KEY = os.getenv('QDRANT_API_KEY', '')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
HYBRID_COLLECTION = os.getenv('QDRANT_HYBRID_COLLECTION', 'stf-hybrid-collection')

qdrant_client = None
if QDRANT_URL and QDRANT_API_KEY:
    try:
        qdrant_client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY, timeout=300)
        logger.info("OK - Cliente Qdrant inicializado")
    except Exception as e:
        logger.error(f"Erro ao inicializar Qdrant: {e}")

if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY
    logger.info("OK - OpenAI API key configurada")


# Modelos Pydantic
class EmbeddingRequest(BaseModel):
    texts: List[str] = Field(..., description="Lista de textos para gerar embeddings")
    model: str = Field(..., description="Modelo a usar: 'bm25' ou 'colbert'")


class BM25Response(BaseModel):
    embeddings: List[dict] = Field(..., description="Lista de sparse embeddings")
    model: str = "bm25"


class ColBERTResponse(BaseModel):
    embeddings: List[List[List[float]]] = Field(..., description="Lista de multivectors")
    model: str = "colbert"


class RerankRequest(BaseModel):
    query: str = Field(..., description="Texto da query")
    documents: List[str] = Field(..., description="Lista de textos dos documentos para reranquear")


class RerankResponse(BaseModel):
    scores: List[float] = Field(..., description="Scores de reranking para cada documento")
    model: str = "colbert"


class HybridSearchRequest(BaseModel):
    query: str = Field(..., description="Query de busca")
    limit: int = Field(default=10, description="Número de resultados")
    mode: str = Field(default="hybrid", description="Modo de busca: 'dense' ou 'hybrid'")


class HybridSearchResponse(BaseModel):
    success: bool
    query: str
    mode: str
    results: List[Dict[str, Any]]
    total: int
    searchTime: int


# Endpoints
@app.get("/health")
async def health_check():
    """Health check detalhado"""
    return {
        "status": "healthy",
        "models": {
            "bm25": {
                "loaded": bm25_model is not None,
                "name": "Qdrant/bm25" if bm25_model else None,
            },
            "colbert": {
                "loaded": colbert_model is not None,
                "name": "colbert-ir/colbertv2.0" if colbert_model else None,
            }
        }
    }


@app.post("/embed/bm25", response_model=BM25Response)
async def generate_bm25_embeddings(request: EmbeddingRequest):
    """
    Gera sparse embeddings usando BM25

    Retorna lista de objetos com 'indices' e 'values'
    """
    if not bm25_model:
        raise HTTPException(status_code=503, detail="Modelo BM25 não carregado")

    try:
        logger.info(f"Gerando {len(request.texts)} BM25 embeddings...")

        # Gerar embeddings
        embeddings_generator = bm25_model.embed(request.texts)
        embeddings = list(embeddings_generator)

        # Converter para formato serializável
        serializable_embeddings = []
        for emb in embeddings:
            serializable_embeddings.append({
                "indices": emb.indices.tolist(),
                "values": emb.values.tolist(),
            })

        logger.info(f"✓ {len(serializable_embeddings)} BM25 embeddings gerados")

        return BM25Response(embeddings=serializable_embeddings)

    except Exception as e:
        logger.error(f"Erro ao gerar BM25 embeddings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/embed/colbert", response_model=ColBERTResponse)
async def generate_colbert_embeddings(request: EmbeddingRequest):
    """
    Gera multivector embeddings usando ColBERT

    Retorna lista de matrizes (tokens x dimensões)
    """
    if not colbert_model:
        raise HTTPException(status_code=503, detail="Modelo ColBERT não carregado")

    try:
        logger.info(f"Gerando {len(request.texts)} ColBERT multivectors...")

        # Gerar embeddings
        embeddings_generator = colbert_model.embed(request.texts)
        embeddings = list(embeddings_generator)

        # Converter para lista de listas
        serializable_embeddings = [emb.tolist() for emb in embeddings]

        logger.info(f"✓ {len(serializable_embeddings)} ColBERT multivectors gerados")

        return ColBERTResponse(embeddings=serializable_embeddings)

    except Exception as e:
        logger.error(f"Erro ao gerar ColBERT embeddings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/embed/query")
async def generate_query_embeddings(text: str, models: List[str] = ["bm25", "colbert"]):
    """
    Gera embeddings para uma query específica

    Útil para queries onde queremos usar query_embed ao invés de embed
    """
    result = {}

    try:
        if "bm25" in models and bm25_model:
            # BM25 não tem query_embed separado, usa embed normal
            embeddings = list(bm25_model.embed([text]))
            result["bm25"] = {
                "indices": embeddings[0].indices.tolist(),
                "values": embeddings[0].values.tolist(),
            }

        if "colbert" in models and colbert_model:
            # ColBERT tem query_embed específico para queries
            query_embedding = next(colbert_model.query_embed(text))
            result["colbert"] = query_embedding.tolist()

        return {"success": True, "embeddings": result}

    except Exception as e:
        logger.error(f"Erro ao gerar query embeddings: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/rerank", response_model=RerankResponse)
async def rerank_documents(request: RerankRequest):
    """
    Reranqueia documentos usando ColBERT MaxSim

    Para cada documento, calcula a similaridade MaxSim entre a query e o documento:
    - Gera embedding da query (query_embed)
    - Gera embeddings dos documentos (passage_embed)
    - Calcula MaxSim: para cada token da query, encontra o token mais similar no documento
    - Retorna scores de similaridade
    """
    if not colbert_model:
        raise HTTPException(status_code=503, detail="Modelo ColBERT não carregado")

    try:
        logger.info(f"Reranqueando {len(request.documents)} documentos com ColBERT...")

        # Gerar embedding da query
        query_embedding = next(colbert_model.query_embed(request.query))  # shape: (query_tokens, 128)

        # Gerar embeddings dos documentos
        doc_embeddings = list(colbert_model.embed(request.documents))  # lista de arrays (doc_tokens, 128)

        # Calcular MaxSim para cada documento
        import numpy as np
        scores = []

        for doc_emb in doc_embeddings:
            # Calcular similaridade cosine entre todos os pares de tokens
            # query_embedding: (query_tokens, 128)
            # doc_emb: (doc_tokens, 128)
            # similarity_matrix: (query_tokens, doc_tokens)

            similarity_matrix = np.dot(query_embedding, doc_emb.T)

            # MaxSim: para cada token da query, pega a max similaridade com qualquer token do doc
            max_similarities = np.max(similarity_matrix, axis=1)  # (query_tokens,)

            # Score final: média das max similaridades
            score = float(np.mean(max_similarities))
            scores.append(score)

        logger.info(f"OK - Reranking concluido. Scores: min={min(scores):.3f}, max={max(scores):.3f}")

        return RerankResponse(scores=scores)

    except Exception as e:
        logger.error(f"Erro ao reranquear documentos: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/search-hybrid", response_model=HybridSearchResponse)
async def hybrid_search(request: HybridSearchRequest):
    """
    Busca Híbrida com Reranking ColBERT

    Pipeline:
    1. Dense search (OpenAI) - top 50
    2. Sparse search (BM25) - top 50
    3. Fusion RRF - top 100 candidatos
    4. ColBERT reranking - top 10 final
    """
    import time
    start_time = time.time()

    try:
        if not qdrant_client:
            raise HTTPException(status_code=503, detail="Qdrant client não inicializado")

        if not OPENAI_API_KEY:
            raise HTTPException(status_code=503, detail="OpenAI API key não configurada")

        logger.info(f"[Hybrid Search] Query: '{request.query}', Mode: {request.mode}")

        # PASSO 1: Gerar Dense Embedding (OpenAI)
        logger.info("[1/5] Gerando dense embedding (OpenAI)...")
        dense_response = openai.embeddings.create(
            model="text-embedding-3-small",
            input=request.query
        )
        dense_embedding = dense_response.data[0].embedding

        # PASSO 2: Gerar Sparse Embedding (BM25)
        logger.info("[2/5] Gerando sparse embedding (BM25)...")
        bm25_embeddings = list(bm25_model.embed([request.query]))
        sparse_embedding = SparseVector(
            indices=bm25_embeddings[0].indices.tolist(),
            values=bm25_embeddings[0].values.tolist()
        )

        # PASSO 3: Busca Híbrida no Qdrant
        logger.info("[3/5] Buscando no Qdrant (híbrido)...")
        search_result = qdrant_client.query_points(
            collection_name=HYBRID_COLLECTION,
            prefetch=[
                Prefetch(query=dense_embedding, using="dense", limit=50),
                Prefetch(query=sparse_embedding, using="sparse", limit=50)
            ],
            query=FusionQuery(fusion=Fusion.RRF),
            limit=100,
            with_payload=True
        )

        candidates = search_result.points if hasattr(search_result, 'points') else []

        logger.info(f"[4/5] {len(candidates)} candidatos obtidos. Reranqueando com ColBERT...")

        if len(candidates) == 0:
            return HybridSearchResponse(
                success=True,
                query=request.query,
                mode=request.mode,
                results=[],
                total=0,
                searchTime=int((time.time() - start_time) * 1000)
            )

        # PASSO 4: Reranking com ColBERT
        documents_to_rerank = [point.payload.get('embeddingText', '') for point in candidates]

        # Gerar embedding da query
        query_embedding = next(colbert_model.query_embed(request.query))

        # Gerar embeddings dos documentos
        doc_embeddings = list(colbert_model.embed(documents_to_rerank))

        # Calcular MaxSim
        import numpy as np
        scores = []
        for doc_emb in doc_embeddings:
            similarity_matrix = np.dot(query_embedding, doc_emb.T)
            max_similarities = np.max(similarity_matrix, axis=1)
            score = float(np.mean(max_similarities))
            scores.append(score)

        logger.info("[5/5] Combinando scores e retornando top resultados...")

        # Combinar resultados
        reranked_results = []
        for i, point in enumerate(candidates):
            reranked_results.append({
                "id": str(point.id),
                "score": scores[i],
                "originalScore": point.score,
                "payload": point.payload
            })

        # Ordenar por score ColBERT
        reranked_results.sort(key=lambda x: x["score"], reverse=True)

        # Top N
        final_results = reranked_results[:request.limit]

        search_time = int((time.time() - start_time) * 1000)
        logger.info(f"OK - Busca híbrida concluída: {len(final_results)} resultados em {search_time}ms")

        return HybridSearchResponse(
            success=True,
            query=request.query,
            mode=request.mode,
            results=final_results,
            total=len(final_results),
            searchTime=search_time
        )

    except Exception as e:
        logger.error(f"Erro na busca híbrida: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Servir arquivos estáticos do frontend (Next.js build)
# A pasta 'static' contém o output do Next.js build
static_dir = os.path.join(os.path.dirname(__file__), "static")

if os.path.exists(static_dir):
    # Mount static files
    app.mount("/static", StaticFiles(directory=static_dir, html=True), name="static")

    # Servir index.html na rota raiz
    @app.get("/")
    async def serve_frontend():
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {"message": "Frontend not built yet. Run build-for-render.sh first."}

    # Catch-all para SPA routing (Next.js)
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # Se for um arquivo específico, servir
        file_path = os.path.join(static_dir, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)

        # Se não, servir index.html (SPA routing)
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)

        raise HTTPException(status_code=404, detail="Not found")

    logger.info(f"OK - Frontend estático configurado: {static_dir}")
else:
    logger.warning(f"Pasta 'static' não encontrada. Frontend não será servido. Execute build-for-render.sh")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
