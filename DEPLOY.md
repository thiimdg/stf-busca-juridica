# 🚀 Guia de Deploy - STF Busca Jurídica Híbrida

Deploy completo (Frontend + Backend) no Render.com

---

## 📋 Pré-requisitos

- [x] Conta no Render.com (gratuita)
- [x] Credenciais do Qdrant Cloud
- [x] API Key da OpenAI
- [x] Node.js e Python instalados localmente

---

## 🛠️ PARTE 1: Preparar Build Local

### **Passo 1: Build do projeto**

**Windows (PowerShell):**
```powershell
.\build-for-render.ps1
```

**Linux/Mac:**
```bash
./build-for-render.sh
```

**O que esse script faz:**
1. Build do Next.js → gera pasta `juridica-search-poc/out/`
2. Copia arquivos para `embedding-service/static/`
3. Verifica se index.html existe

**Tempo estimado:** 2-3 minutos

---

### **Passo 2: Testar localmente (opcional mas recomendado)**

```powershell
cd embedding-service

# Configurar variáveis de ambiente
cp .env.example .env
# Edite .env com suas credenciais

# Rodar servidor
python main.py
```

Acesse: `http://localhost:8000`

- ✅ Deve carregar a interface do Next.js
- ✅ Busca híbrida deve funcionar
- ✅ Logs devem mostrar pipeline completo

---

## 🌐 PARTE 2: Deploy no Render

### **Passo 1: Preparar repositório (IMPORTANTE)**

Você tem 2 opções:

#### **Opção A: Deploy via GitHub (RECOMENDADO)**

1. Criar repositório no GitHub
2. Fazer push do código:

```bash
cd "/mnt/e/Code/qdrant migration"
git init
git add .
git commit -m "Deploy: STF busca jurídica híbrida"
git remote add origin https://github.com/seu-usuario/stf-busca.git
git push -u origin main
```

#### **Opção B: Deploy direto (sem Git)**

Fazer upload manual dos arquivos (mais trabalhoso)

---

### **Passo 2: Criar Web Service no Render**

1. Acesse: https://dashboard.render.com
2. Clique em **"New +"** → **"Web Service"**
3. Conecte seu repositório GitHub (ou faça upload manual)

**Configurações:**

| Campo | Valor |
|-------|-------|
| **Name** | `stf-busca-juridica` |
| **Region** | `Frankfurt (EU Central)` ou `Oregon (US West)` |
| **Branch** | `main` |
| **Root Directory** | `embedding-service` |
| **Environment** | `Docker` |
| **Instance Type** | `Free` |

---

### **Passo 3: Configurar Variáveis de Ambiente**

No dashboard do Render, vá em **"Environment"** e adicione:

```
QDRANT_URL=https://63488af9-0ab1-442e-9791-7b13594a43b4.us-east-1-1.aws.cloud.qdrant.io
QDRANT_API_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.Ucmy3H2dU_ROQLiBx7aGhqEEkdqBlI1QGYlFXzP9ZTM
QDRANT_HYBRID_COLLECTION=stf-hybrid-collection
OPENAI_API_KEY=sk-sua-key-aqui
```

⚠️ **IMPORTANTE:** Substitua `OPENAI_API_KEY` pela sua key real!

---

### **Passo 4: Deploy**

1. Clique em **"Create Web Service"**
2. Render vai:
   - Detectar o Dockerfile
   - Build da imagem Docker
   - Baixar modelos FastEmbed (~600MB)
   - Iniciar o serviço

**Tempo estimado:** 10-15 minutos (primeiro deploy)

---

## ✅ PARTE 3: Verificar Deploy

### **Passo 1: Aguardar build completar**

Você verá logs em tempo real:
```
Building...
Step 1/10 : FROM python:3.11-slim
...
Downloading FastEmbed models...
✓ Modelo BM25 carregado
✓ Modelo ColBERT carregado
✓ OK - Frontend estático configurado
==> Your service is live 🎉
```

### **Passo 2: Acessar sua aplicação**

URL será algo como:
```
https://stf-busca-juridica.onrender.com
```

### **Passo 3: Testar busca**

1. Acesse a URL
2. Digite uma busca: "aposentadoria especial"
3. Aguarde ~2-3 segundos
4. Resultados devem aparecer

---

## ⚠️ LIMITAÇÕES DO PLANO FREE

| Limitação | Detalhes |
|-----------|----------|
| **Hibernação** | Após 15 min sem uso, serviço hiberna |
| **Cold Start** | Primeira request após hibernar: ~30-40s |
| **RAM** | 512MB (suficiente) |
| **CPU** | Compartilhada |
| **Build time** | Até 90 min/mês grátis |

**Dica:** Primeira busca do dia será lenta (cold start). Depois fica normal.

---

## 🔄 PARTE 4: Updates Futuros

### **Atualizar código:**

1. Fazer mudanças localmente
2. Rodar `build-for-render.ps1` novamente
3. Commit e push:

```bash
git add .
git commit -m "Update: descrição da mudança"
git push
```

4. Render detecta push e faz redeploy automático

---

## 🐛 Troubleshooting

### **Problema: "Frontend not built yet"**

**Solução:**
```bash
# Rodar build novamente
.\build-for-render.ps1

# Verificar se pasta static foi criada
ls embedding-service/static
# Deve ter index.html
```

### **Problema: "Modelo não carregado"**

**Logs mostram:**
```
Erro ao carregar BM25: ...
```

**Solução:**
- Render free tier tem 512MB RAM
- FastEmbed precisa de ~400MB
- Se falhar, considere upgrade para plano pago ($7/mês)

### **Problema: Busca retorna erro 503**

**Causa:** Qdrant ou OpenAI não configurados

**Solução:**
1. Verificar env vars no dashboard do Render
2. Conferir se API keys estão corretas
3. Ver logs: `Render Dashboard → Logs`

### **Problema: Cold start muito lento**

**Normal!** Primeiro request após hibernar:
- Download de modelos: ~15s
- Carregamento: ~10s
- Primeira busca: ~5s
- **Total: ~30s**

Depois disso, buscas levam ~2s normais.

---

## 💰 Custos

| Serviço | Plano | Custo |
|---------|-------|-------|
| **Render** | Free | R$ 0 |
| **Qdrant** | Free (1GB) | R$ 0 |
| **OpenAI** | Pay-as-you-go | ~R$ 0,01/busca |

**Custo total estimado:** R$ 0-5/mês (depende do uso)

---

## 📊 Monitoramento

### **Ver logs em tempo real:**

```
Render Dashboard → Your Service → Logs
```

### **Métricas úteis:**

- **Response time:** ~2-3s (normal)
- **RAM usage:** ~400MB (normal)
- **CPU:** <50% (normal)

---

## 🎉 Pronto!

Sua aplicação está no ar com:
- ✅ Frontend Next.js
- ✅ Backend FastAPI
- ✅ Busca híbrida (BM25 + ColBERT)
- ✅ 100% grátis (com limitações)

**URL:** https://seu-app.onrender.com

---

## 📞 Suporte

- **Render Docs:** https://render.com/docs
- **Qdrant Docs:** https://qdrant.tech/documentation
- **FastEmbed:** https://github.com/qdrant/fastembed

---

**Última atualização:** 2025-10-17
