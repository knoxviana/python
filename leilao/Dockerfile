# Imagem do Scanner de Leilões. Construir a partir da raiz do repositório:
#   docker build -f leilao/Dockerfile -t leiloes .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DADOS_DIR=/data HOST=0.0.0.0 PORT=8000
WORKDIR /app
COPY leilao/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY leilao /app/leilao
RUN rm -rf /app/leilao/dados /app/leilao/tests && useradd -m app && mkdir -p /data && chown app /data
USER app
EXPOSE 8000
CMD ["python", "-m", "leilao", "--servidor"]
