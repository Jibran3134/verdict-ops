ARG BASE_IMAGE=verdictops-base:dev
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS semantic
WORKDIR /deps
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/semantic -r requirements.txt fastembed==0.9.1
ENV PYTHONPATH=/semantic/lib/python3.12/site-packages
RUN mkdir -p /models && python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/models')"
FROM ${BASE_IMAGE}
USER root
COPY --from=semantic /semantic /usr/local
COPY --from=semantic --chown=app:app /models /models
USER app
ENV SERVICE_ROLE=kb SEMANTIC_MODEL=BAAI/bge-small-en-v1.5
