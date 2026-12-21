FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app ./app
# The cost model ships ready-trained in app/ml/cost_model.joblib, so a start does not train it.
# Settings (DATABASE_URL, API keys, CORS_ORIGINS) come from the host's environment variables.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
