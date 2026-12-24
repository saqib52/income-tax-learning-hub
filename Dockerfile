FROM python:3.13-slim

WORKDIR /app

COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

COPY src ./src
COPY data/processed ./data/processed
COPY data/learning ./data/learning

ENV PYTHONPATH=/app/src
ENV PORT=8000

EXPOSE 8000

CMD ["sh", "-c", "uvicorn tax_lab.api.main:app --app-dir src --host 0.0.0.0 --port ${PORT:-8000}"]
