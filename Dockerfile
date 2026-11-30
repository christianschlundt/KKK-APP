FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=pip_ca \
    if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi \
    && pip install --no-cache-dir -r requirements.txt \
    && useradd --create-home app \
    && mkdir -p /data \
    && chown app:app /data
COPY app ./app
COPY scripts ./scripts
RUN chmod -R a+rX ./app ./scripts
USER app
ENV DATA_DIR=/data PORT=8000 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
EXPOSE 8000
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --workers 1 --port ${PORT:-8000}"]
