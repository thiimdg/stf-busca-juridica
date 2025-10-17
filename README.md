# 🔍 STF Busca Jurídica - Híbrida

Sistema de busca híbrida para decisões do Supremo Tribunal Federal (STF) utilizando:
- **Dense embeddings** (OpenAI text-embedding-3-small)
- **Sparse embeddings** (BM25 via FastEmbed)
- **ColBERT reranking** (late interaction)

187,788 documentos jurídicos indexados com busca semântica avançada.

---

## 🚀 Stack Tecnológico

- **Backend**: FastAPI + FastEmbed + Qdrant
- **Frontend**: Next.js 14 (static export)
- **ML Models**: BM25 + ColBERT v2.0
- **Vector DB**: Qdrant Cloud
- **LLM**: OpenAI API

---

## 📦 Deploy

Este projeto está configurado para deploy no **Render.com** (free tier).

**Guia completo:** Ver [DEPLOY.md](./DEPLOY.md)

**Resumo:**
1. Fork este repositório
2. Conectar ao Render
3. Configurar variáveis de ambiente
4. Deploy automático!

---

## 🔧 Desenvolvimento Local

### **Pré-requisitos:**
- Python 3.11+
- Credenciais: Qdrant Cloud + OpenAI API

### **Setup:**

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar env vars
cp .env.example .env
# Editar .env com suas credenciais

# 3. Rodar servidor
python main.py
```

Acesse: http://localhost:8000

---

## 📊 API Endpoints

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/` | GET | Frontend (interface web) |
| `/health` | GET | Health check |
| `/api/search-hybrid` | POST | Busca híbrida completa |
| `/embed/bm25` | POST | Gerar embeddings BM25 |
| `/rerank` | POST | Reranking ColBERT |

---

## 🎯 Pipeline de Busca

```
Query do usuário
    ↓
[1] Dense Embedding (OpenAI)
    ↓
[2] Sparse Embedding (BM25)
    ↓
[3] Hybrid Search (Qdrant)
    - Prefetch Dense (top 50)
    - Prefetch Sparse (top 50)
    - RRF Fusion (top 100)
    ↓
[4] ColBERT Reranking (top 10)
    ↓
Resultados finais
```

---

## 📁 Estrutura do Projeto

```
stf-busca-juridica/
├── main.py              # Backend FastAPI
├── requirements.txt     # Dependências Python
├── Dockerfile          # Container para Render
├── .dockerignore       # Excluir do build
├── .env.example        # Template de env vars
├── static/             # Frontend Next.js (gerado pelo build)
│   ├── index.html
│   └── ...
├── DEPLOY.md           # Guia de deploy
└── README.md          # Este arquivo
```

---

## ⚙️ Variáveis de Ambiente

```bash
QDRANT_URL=https://seu-cluster.cloud.qdrant.io
QDRANT_API_KEY=sua-api-key
QDRANT_HYBRID_COLLECTION=stf-hybrid-collection
OPENAI_API_KEY=sk-sua-key
PORT=8000
```

---

## 📈 Performance

| Métrica | Valor |
|---------|-------|
| **Latência média** | ~2-3s |
| **Cold start** | ~30s (Render free tier) |
| **Precisão** | +30-40% vs dense-only |
| **Documentos** | 187,788 |

---

## 📄 Licença

MIT License

---

## 🤝 Contribuindo

Pull requests são bem-vindos!

---

**Desenvolvido com Claude Code**
