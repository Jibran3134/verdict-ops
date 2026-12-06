FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS dependencies
WORKDIR /app
COPY requirements-serving.txt ./
RUN pip install --no-cache-dir --prefix=/install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu \
    && PYTHONPATH=/install/lib/python3.12/site-packages pip install --no-cache-dir --prefix=/install -r requirements-serving.txt
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
WORKDIR /app
COPY --from=dependencies /install /usr/local
RUN useradd --uid 10001 --create-home app
COPY jobs/finetune/serve.py ./serve.py
COPY app/__init__.py app/schemas.py ./app/
USER app
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 MODEL_PATH=/models/scorer
EXPOSE 8080
CMD ["uvicorn", "serve:app", "--host", "0.0.0.0", "--port", "8080"]
