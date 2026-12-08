"""Outbox relay and callback consumer in one process."""
import asyncio
import json
import logging

import httpx
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from sqlalchemy import select, update, func

from . import config, keys, logging_setup
from .db import DeadLetter, Ledger, Outbox, sessions

log = logging.getLogger("worker")


async def relay(producer: AIOKafkaProducer) -> None:
    """Publish unsent outbox rows. A row is marked sent only after the broker acks it."""
    while True:
        async with sessions()() as s:
            rows = (await s.execute(select(Outbox).where(Outbox.sent_at.is_(None)).order_by(Outbox.id).limit(100))).scalars().all()
            for row in rows:
                payload = {"event_id": row.id, **row.payload}
                await producer.send_and_wait(row.topic, json.dumps(payload).encode(), key=row.event_key.encode())
                await s.execute(update(Outbox).where(Outbox.id == row.id).values(sent_at=func.now()))
                await s.commit()
                log.info("event published", extra={"extra_fields": {"event_id": row.id, "idem_key": row.event_key}})
        await asyncio.sleep(0.3)


async def deliver(client: httpx.AsyncClient, event: dict) -> None:
    url = event.get("callback_url")
    if not url:
        return
    attempts = config.CALLBACK_MAX_ATTEMPTS()
    delays = keys.backoff_delays(attempts, config.CALLBACK_BACKOFF_BASE())
    last_error = ""
    for attempt in range(1, attempts + 1):
        try:
            resp = await client.post(url, json=event)
            resp.raise_for_status()
            await set_status(event["idem_key"], "notified")
            log.info("callback delivered", extra={"extra_fields": {"event_id": event["event_id"], "attempt": attempt}})
            return
        except Exception as exc:  # any failure is retried
            last_error = f"{type(exc).__name__}: {exc}"
            log.warning("callback failed", extra={"extra_fields": {"event_id": event["event_id"], "attempt": attempt, "error": last_error}})
            if attempt < attempts:
                await asyncio.sleep(delays[attempt - 1])
    async with sessions()() as s, s.begin():
        s.add(DeadLetter(event_id=event["event_id"], attempts=attempts, last_error=last_error[:1000]))
    await set_status(event["idem_key"], "dead")
    log.error("callback dead-lettered", extra={"extra_fields": {"event_id": event["event_id"], "attempts": attempts}})


async def set_status(idem_key: str, status: str) -> None:
    async with sessions()() as s, s.begin():
        await s.execute(update(Ledger).where(Ledger.idem_key == idem_key).values(status=status))


async def consume() -> None:
    consumer = AIOKafkaConsumer(config.KAFKA_TOPIC(), bootstrap_servers=config.KAFKA_BOOTSTRAP(), group_id="callback-worker", auto_offset_reset="earliest")
    await consumer.start()
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            async for msg in consumer:
                await deliver(client, json.loads(msg.value))
    finally:
        await consumer.stop()


async def start_producer() -> AIOKafkaProducer:
    for _ in range(60):
        try:
            producer = AIOKafkaProducer(bootstrap_servers=config.KAFKA_BOOTSTRAP())
            await producer.start()
            return producer
        except Exception as exc:
            log.warning("kafka not ready", extra={"extra_fields": {"error": str(exc)}})
            await asyncio.sleep(2)
    raise RuntimeError("kafka unavailable")


async def forever(name: str, make) -> None:
    """Restart a loop after any failure (broker or database not ready yet)."""
    while True:
        try:
            await make()
        except Exception as exc:
            log.warning("loop restarting", extra={"extra_fields": {"loop": name, "error": str(exc)[:200]}})
            await asyncio.sleep(2)


async def run_relay() -> None:
    producer = await start_producer()
    try:
        await relay(producer)
    finally:
        await producer.stop()


async def main() -> None:
    logging_setup.setup()
    log.info("worker started")
    await asyncio.gather(forever("relay", run_relay), forever("consume", consume))


if __name__ == "__main__":
    asyncio.run(main())
