import os


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"missing environment variable {name}")
    return value


MYSQL_URL = lambda: env("GATEWAY_MYSQL_URL")  # noqa: E731
REDIS_URL = lambda: env("REDIS_URL")  # noqa: E731
KAFKA_BOOTSTRAP = lambda: env("KAFKA_BOOTSTRAP")  # noqa: E731
KAFKA_TOPIC = lambda: env("KAFKA_TOPIC", "payments.received")  # noqa: E731
INFERENCE_URL = lambda: env("INFERENCE_URL")  # noqa: E731
CALLBACK_MAX_ATTEMPTS = lambda: int(env("CALLBACK_MAX_ATTEMPTS", "3"))  # noqa: E731
CALLBACK_BACKOFF_BASE = lambda: float(env("CALLBACK_BACKOFF_BASE_SECONDS", "0.2"))  # noqa: E731
