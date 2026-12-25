FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

ENV PROJECT_ROOT=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements.txt

# Resolve cross-package imports
COPY backend/ .
COPY classification_tool/ ./classification_tool/
COPY llm_engine/ ./llm_engine/
COPY db_sim/ ./db_sim/

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/', timeout=5).read()"

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]