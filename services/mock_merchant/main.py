"""Stand-in merchant callback target: /ok always succeeds, /fail always returns 500."""
import logging

from fastapi import FastAPI, HTTPException, Request

from gateway import logging_setup

logging_setup.setup()
log = logging.getLogger("mock-merchant")
app = FastAPI(title="Mock merchant")
received: list[dict] = []


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.post("/ok")
async def ok(request: Request):
    body = await request.json()
    received.append(body)
    log.info("callback received", extra={"extra_fields": {"idem_key": body.get("idem_key")}})
    return {"received": True}


@app.post("/fail")
async def fail():
    raise HTTPException(status_code=500, detail="merchant down")


@app.get("/received")
async def list_received():
    return {"count": len(received), "items": received[-20:]}
