FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY services/gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY services/gateway/gateway gateway
COPY services/mock_merchant mock_merchant
COPY migrations/mysql migrations/mysql
EXPOSE 8000
CMD ["sh", "-c", "alembic -c migrations/mysql/alembic.ini upgrade head && exec uvicorn gateway.main:app --host 0.0.0.0 --port 8000"]
