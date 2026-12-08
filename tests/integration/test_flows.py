import asyncio
import json
import os
import uuid

import httpx
import pytest
from aiokafka import AIOKafkaConsumer

from conftest import artifact

MERCHANT = os.environ.get("MERCHANT_URL", "http://mock-merchant:9000")
MERCHANT_CHECK = os.environ.get("MERCHANT_CHECK_URL", MERCHANT)
KAFKA = os.environ.get("KAFKA_BOOTSTRAP")
TOPIC = os.environ.get("KAFKA_TOPIC", "payments.received")


def webhook(path: str = "ok") -> dict:
    return {"merchant_id": "m-demo", "amount": 25000, "currency": "USD", "callback_url": f"{MERCHANT}/{path}"}


async def wait_for(check, timeout: float = 20):
    end = asyncio.get_event_loop().time() + timeout
    while asyncio.get_event_loop().time() < end:
        value = await check()
        if value:
            return value
        await asyncio.sleep(0.5)
    raise AssertionError("condition not reached in time")


async def kafka_messages_for(key: str, settle: float = 3.0) -> list[dict]:
    """Read the topic from the start and return every event with this idempotency key."""
    consumer = AIOKafkaConsumer(TOPIC, bootstrap_servers=KAFKA, auto_offset_reset="earliest", group_id=None)
    await consumer.start()
    found: list[dict] = []
    try:
        deadline = asyncio.get_event_loop().time() + 20
        while asyncio.get_event_loop().time() < deadline:
            batch = await consumer.getmany(timeout_ms=1000)
            for msgs in batch.values():
                found += [json.loads(m.value) for m in msgs if m.key and m.key.decode() == key]
            if found:
                break
        await asyncio.sleep(settle)
        batch = await consumer.getmany(timeout_ms=1000)
        for msgs in batch.values():
            found += [json.loads(m.value) for m in msgs if m.key and m.key.decode() == key]
    finally:
        await consumer.stop()
    return found


async def test_webhook_to_ledger_to_callback(client):
    key = f"flow-{uuid.uuid4()}"
    r = await client.post("/v1/webhooks/payments", json=webhook("ok"), headers={"Idempotency-Key": key})
    assert r.status_code == 200 and r.json()["duplicate"] is False

    async def notified():
        rows = (await client.get("/v1/ledger", params={"idem_key": key})).json()["rows"]
        return rows and rows[0]["status"] == "notified"

    await wait_for(notified)
    if MERCHANT_CHECK:
        async with httpx.AsyncClient() as m:
            received = (await m.get(f"{MERCHANT_CHECK}/received")).json()["items"]
        assert any(x["idem_key"] == key for x in received)


async def test_replay_100_times_gives_one_row_and_one_event(client):
    key = f"replay-{uuid.uuid4()}"
    results = await asyncio.gather(*[
        client.post("/v1/webhooks/payments", json=webhook("ok"), headers={"Idempotency-Key": key}) for _ in range(100)
    ])
    assert all(r.status_code == 200 for r in results)
    created = sum(1 for r in results if r.json()["duplicate"] is False)
    duplicates = sum(1 for r in results if r.json()["duplicate"] is True)

    ledger = (await client.get("/v1/ledger", params={"idem_key": key})).json()
    assert len(ledger["rows"]) == 1
    assert ledger["events_for_key"] == 1

    lines = [f"idempotency key: {key}", f"requests sent: 100", f"accepted as new: {created}", f"answered as duplicate: {duplicates}",
             f"ledger rows for key: {len(ledger['rows'])}", f"outbox events for key: {ledger['events_for_key']}"]
    if KAFKA:
        events = await kafka_messages_for(key)
        lines.append(f"kafka events on {TOPIC} for key: {len(events)}")
        artifact("kafka-consume.txt", f"topic {TOPIC}, key {key}\n" + "\n".join(json.dumps(e) for e in events) + f"\n-- {len(events)} event(s)\n")
        assert len(events) == 1
    assert created == 1 and duplicates == 99
    artifact("replay-100.txt", "\n".join(lines) + "\nRESULT: 1 ledger row, 1 event\n")


async def test_failing_callback_ends_in_dead_letter(client):
    key = f"dlq-{uuid.uuid4()}"
    r = await client.post("/v1/webhooks/payments", json=webhook("fail"), headers={"Idempotency-Key": key})
    assert r.status_code == 200

    async def dead():
        rows = (await client.get("/v1/ledger", params={"idem_key": key})).json()["rows"]
        return rows and rows[0]["status"] == "dead"

    await wait_for(dead)
    letters = (await client.get("/v1/dead-letters", params={"limit": 50})).json()
    mine = [x for x in letters if "merchant down" in x["last_error"] or "500" in x["last_error"]]
    assert mine and mine[0]["attempts"] == 3
    artifact("dead-letter.txt", "dead-letter rows (newest first):\n" + "\n".join(json.dumps(x) for x in letters[:5]) + "\n")


async def test_predict_returns_score_and_model_version(client):
    r = await client.post("/v1/predict", json={"amount": 250000, "merchant_age_days": 10, "country_risk": 0.9})
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["score"] <= 1 and body["model_version"] == "1.0.0"
    inference = os.environ.get("INFERENCE_URL")
    models = []
    if inference:
        async with httpx.AsyncClient() as c:
            models = (await c.get(f"{inference}/models")).json()
    artifact("predict.txt", f"POST /v1/predict -> {json.dumps(body)}\nGET /models (postgres registry) -> {json.dumps(models)}\n")


async def test_missing_idempotency_key_is_rejected(client):
    r = await client.post("/v1/webhooks/payments", json=webhook("ok"))
    assert r.status_code == 400
