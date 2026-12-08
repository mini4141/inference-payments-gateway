import os
from pathlib import Path

import httpx
import pytest

BASE_URL = os.environ.get("BASE_URL", "http://localhost:18000")
OUT = Path(os.environ.get("PROOF_OUT", "/out"))


@pytest.fixture
async def client():
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30) as c:
        yield c


def artifact(name: str, text: str) -> None:
    """Save evidence next to the test report when the output folder is mounted."""
    if OUT.is_dir():
        (OUT / name).write_text(text)
