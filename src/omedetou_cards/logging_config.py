import json
import logging


LOGGER = logging.getLogger("omedetou.workflow")
FORBIDDEN_KEYS = {"text", "prompt", "response", "content", "api_key", "authorization"}


def configure_logging() -> None:
    if not LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = True


def log_event(stage: str, run_id: str, **metadata: int | str | bool) -> None:
    blocked = FORBIDDEN_KEYS.intersection(key.lower() for key in metadata)
    if blocked:
        raise ValueError(f"Forbidden log metadata: {', '.join(sorted(blocked))}")
    LOGGER.info(json.dumps({"stage": stage, "run_id": run_id, **metadata}, ensure_ascii=False, sort_keys=True))
