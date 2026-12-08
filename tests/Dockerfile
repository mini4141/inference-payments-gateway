FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/work/services/gateway
WORKDIR /work
RUN pip install --no-cache-dir pytest==8.3.4 pytest-asyncio==0.25.0 httpx==0.28.1 aiokafka==0.12.0
COPY services/gateway/gateway services/gateway/gateway
CMD ["pytest"]
