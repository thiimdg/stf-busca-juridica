# Dockerfile para deploy no Render
# Build: docker build -t stf-busca-juridica .
# Run: docker run -p 8000:8000 --env-file .env stf-busca-juridica

FROM python:3.11-slim

# Definir diretório de trabalho
WORKDIR /app

# Instalar dependências do sistema necessárias
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código da aplicação
COPY main.py .

# Copiar arquivos estáticos do frontend (Next.js build)
# Esta pasta é gerada pelo script build-for-render.sh
COPY static ./static

# Expor porta
EXPOSE 8000

# Variáveis de ambiente (serão sobrescritas pelo Render)
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# Comando para iniciar o servidor
# Render vai usar a porta definida em $PORT
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
