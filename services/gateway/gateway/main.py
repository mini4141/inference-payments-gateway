import asyncio
import logging
from contextlib import asynccontextmanager

import httpx
import redis.asyncio as aioredis
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from . import config, keys, logging_setup, rules
from .db import DeadLetter, Ledger, Outbox, sessions

logging_setup.setup()
log = logging.getLogger("gateway")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = aioredis.from_url(config.REDIS_URL(), decode_responses=True)
    app.state.http = httpx.AsyncClient(timeout=10)
    yield
    await app.state.http.aclose()
    await app.state.redis.aclose()


app = FastAPI(title="Inference Payments Gateway", version="1.0.0", lifespan=lifespan)


class Webhook(BaseModel):
    merchant_id: str = Field(min_length=1, max_length=64)
    amount: int = Field(gt=0, description="amount in cents")
    currency: str = Field(default="USD", min_length=3, max_length=3)
    callback_url: str | None = None


class PredictRequest(BaseModel):
    amount: int = Field(gt=0)
    merchant_age_days: int = Field(ge=0)
    country_risk: float = Field(ge=0, le=1)


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/v1/webhooks/payments")
async def receive_webhook(body: Webhook, idempotency_key: str | None = Header(default=None)):
    try:
        key = keys.validate_key(idempotency_key)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    r = app.state.redis
    claimed = await r.set(keys.redis_key(key), "1", nx=True, ex=86400)
    if not claimed:
        log.info("duplicate webhook", extra={"extra_fields": {"idem_key": key, "source": "redis"}})
        return {"idem_key": key, "duplicate": True}
    event = {"idem_key": key, **body.model_dump(), "rule": rules.apply_rule(body.amount, body.currency)}
    try:
        async with sessions()() as s, s.begin():
            s.add(Ledger(idem_key=key, merchant_id=body.merchant_id, amount=body.amount, currency=body.currency.upper()))
            s.add(Outbox(topic=config.KAFKA_TOPIC(), event_key=key, payload=event))
    except IntegrityError:
        log.info("duplicate webhook", extra={"extra_fields": {"idem_key": key, "source": "mysql"}})
        return {"idem_key": key, "duplicate": True}
    except Exception:
        await r.delete(keys.redis_key(key))
        raise
    log.info("webhook accepted", extra={"extra_fields": {"idem_key": key, "merchant_id": body.merchant_id}})
    return {"idem_key": key, "duplicate": False}


@app.get("/v1/ledger")
async def list_ledger(idem_key: str | None = None, limit: int = 20):
    async with sessions()() as s:
        q = select(Ledger).order_by(Ledger.id.desc()).limit(min(limit, 100))
        if idem_key:
            q = q.where(Ledger.idem_key == idem_key)
        rows = (await s.execute(q)).scalars().all()
        total = (await s.execute(select(func.count()).select_from(Ledger))).scalar_one()
        events = (await s.execute(select(func.count()).select_from(Outbox).where(Outbox.event_key == idem_key))).scalar_one() if idem_key else None
    return {
        "total": total,
        "events_for_key": events,
        "rows": [{"id": x.id, "idem_key": x.idem_key, "merchant_id": x.merchant_id, "amount": x.amount, "currency": x.currency, "status": x.status} for x in rows],
    }


@app.get("/v1/dead-letters")
async def dead_letters(limit: int = 20):
    async with sessions()() as s:
        rows = (await s.execute(select(DeadLetter).order_by(DeadLetter.id.desc()).limit(min(limit, 100)))).scalars().all()
    return [{"id": x.id, "event_id": x.event_id, "attempts": x.attempts, "last_error": x.last_error} for x in rows]


@app.post("/v1/predict")
async def predict(body: PredictRequest):
    resp = await app.state.http.post(f"{config.INFERENCE_URL()}/predict", json=body.model_dump())
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="inference service error")
    return resp.json()
