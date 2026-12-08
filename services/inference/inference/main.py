import json
import logging
import os
import sys
from contextlib import asynccontextmanager

import joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field
from sqlalchemy import BigInteger, JSON, String, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

MODEL_DIR = os.environ.get("MODEL_DIR", "/app/model")
MODEL_NAME = "payment-risk"


class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {"ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "level": record.levelname, "logger": record.name, "msg": record.getMessage()}
        data.update(getattr(record, "extra_fields", {}))
        return json.dumps(data)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
logging.getLogger().handlers = [handler]
logging.getLogger().setLevel(logging.INFO)
log = logging.getLogger("inference")


class Base(DeclarativeBase):
    pass


class ModelRow(Base):
    __tablename__ = "models"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64))
    version: Mapped[str] = mapped_column(String(32))
    metrics_json: Mapped[dict] = mapped_column(JSON)


class PredictRequest(BaseModel):
    amount: int = Field(gt=0)
    merchant_age_days: int = Field(ge=0)
    country_risk: float = Field(ge=0, le=1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = joblib.load(f"{MODEL_DIR}/model.joblib")
    metrics = json.load(open(f"{MODEL_DIR}/metrics.json"))
    app.state.version = metrics["version"]
    engine = create_async_engine(os.environ["INFERENCE_PG_URL"], pool_pre_ping=True)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    app.state.sessions = sessions
    async with sessions() as s, s.begin():
        exists = (await s.execute(select(ModelRow).where(ModelRow.name == MODEL_NAME, ModelRow.version == metrics["version"]))).first()
        if not exists:
            s.add(ModelRow(name=MODEL_NAME, version=metrics["version"], metrics_json=metrics))
    log.info("model registered", extra={"extra_fields": {"model": MODEL_NAME, "version": metrics["version"]}})
    yield
    await engine.dispose()


app = FastAPI(title="Inference service", version="1.0.0", lifespan=lifespan)


@app.get("/healthz")
async def healthz():
    return {"status": "ok", "model_version": app.state.version}


@app.get("/models")
async def models():
    async with app.state.sessions() as s:
        rows = (await s.execute(select(ModelRow).order_by(ModelRow.id))).scalars().all()
    return [{"id": r.id, "name": r.name, "version": r.version, "metrics": r.metrics_json} for r in rows]


@app.post("/predict")
async def predict(body: PredictRequest):
    score = float(app.state.model.predict_proba([[body.amount, body.merchant_age_days, body.country_risk]])[0][1])
    log.info("prediction served", extra={"extra_fields": {"model": MODEL_NAME, "version": app.state.version, "score": round(score, 4)}})
    return {"score": round(score, 4), "model": MODEL_NAME, "model_version": app.state.version}
