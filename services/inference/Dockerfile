FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MODEL_DIR=/app/model
WORKDIR /app
COPY services/inference/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/inference/inference inference
COPY migrations/postgres migrations/postgres
RUN mkdir model && python -m inference.train model
EXPOSE 8001
CMD ["sh", "-c", "alembic -c migrations/postgres/alembic.ini upgrade head && exec uvicorn inference.main:app --host 0.0.0.0 --port 8001"]
