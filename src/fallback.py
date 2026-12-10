"""Bounded repair inputs and local dead-letter persistence."""
import json
import os
from pathlib import Path
from uuid import uuid4

from json_repair import repair_json

CONTEXT_LIMIT = 4_000
PAYLOAD_LIMIT = 50_000


def corrective_prompt(source: str, payload: str, errors: list[dict]) -> str:
    # Preserve the header and footer, where invoice identifiers and totals commonly appear.
    if len(source) > CONTEXT_LIMIT:
        half = CONTEXT_LIMIT // 2
        source = source[:half] + "\n[Middle omitted]\n" + source[-half:]
    correction = {
        "task": "Correct the previous extraction using the supplied source and validation errors.",
        "source_excerpt": source,
        "previous_output_excerpt": payload[:3000],
        "validation_errors": errors[:12],
    }
    return json.dumps(correction, ensure_ascii=False)


def repaired_json(payload: str) -> dict | None:
    if not payload or len(payload) > PAYLOAD_LIMIT:
        return None
    value = repair_json(payload, return_objects=True)
    return value if isinstance(value, dict) else None


def write_dead_letter(directory: Path, payload: str, errors: list[str], attempts: int) -> str:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    identifier = uuid4().hex
    pending = directory / f".{identifier}.tmp"
    destination = directory / f"{identifier}.json"
    try:
        fd = os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump({
                "status": "DLQ_FAILED",
                "attempts": attempts,
                "last_payload": payload[:PAYLOAD_LIMIT],
                "validation_log": errors,
            }, file, ensure_ascii=False, indent=2)
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)
    return identifier
