FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime
RUN useradd --uid 10001 --create-home app
WORKDIR /app
COPY --from=build /install /usr/local
COPY --chown=app:app app ./app
COPY --chown=app:app jobs ./jobs
COPY --chown=app:app config ./config
COPY --chown=app:app rubrics ./rubrics
COPY --chown=app:app eval ./eval
COPY --chown=app:app data/snapshots ./data/snapshots
RUN mkdir -p data/runtime && chown -R app:app data
USER app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
FROM runtime AS test
USER root
COPY requirements-dev.txt .
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY tests ./tests
COPY pyproject.toml .
USER app
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--basetemp=/tmp/verdictops-tests"]
