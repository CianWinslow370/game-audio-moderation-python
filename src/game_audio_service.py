from __future__ import annotations

import base64
import os
import uuid
from dataclasses import dataclass
from typing import Any

import requests
from openai import OpenAI


BASE_URL = "https://api.infrai.cc/v1"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request failed: {code}")
        self.code = code
        self.detail = detail
        self.status = status


def _envelope(response: requests.Response) -> dict[str, Any]:
    payload = response.json()
    if not payload.get("ok"):
        error = payload.get("error") or {}
        raise InfraiError(error.get("code", "REQUEST_FAILED"), error, response.status_code)
    return payload


def _storage_request(method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
    key = os.environ["INFRAI_API_KEY"]
    for attempt in range(3):
        response = requests.request(
            method=method,
            url=f"{BASE_URL}{path}",
            headers={"Authorization": f"Bearer {key}"},
            json=body,
            timeout=30,
        )
        if response.status_code != 429:
            return _envelope(response)
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            import time
            time.sleep(float(retry_after))
        else:
            import time
            time.sleep(2**attempt)
    return _envelope(response)


def ensure_bucket(bucket: str) -> None:
    _storage_request("POST", "/storage/bucket/create", {"name": bucket})


def presign_audio(bucket: str, key: str, content_type: str = "audio/wav") -> str:
    result = _storage_request(
        "POST",
        f"/storage/object/presign/{bucket}/{key}",
        {
            "op": "put",
            "expires_seconds": 900,
            "content_type": content_type,
            "idempotency_key": str(uuid.uuid4()),
        },
    )
    return result["data"]["url"]


@dataclass(frozen=True)
class ModerationDecision:
    action: str
    reason: str


def choose_action(player_id: str, transcript: str) -> ModerationDecision:
    """Turn a player transcript into one observable queue decision."""
    ai = OpenAI(base_url="https://api.infrai.cc/v1", api_key=os.environ["INFRAI_API_KEY"])
    response = ai.chat.completions.create(
        model="auto",
        messages=[
            {
                "role": "system",
                "content": "Classify game voice text. Reply exactly ACTION=<allow|review>, REASON=<short reason>.",
            },
            {"role": "user", "content": f"player_id={player_id}\ntranscript={transcript}"},
        ],
    )
    text = response.choices[0].message.content or "ACTION=review, REASON=empty model response"
    action = "allow" if "ACTION=allow" in text else "review"
    reason = text.split("REASON=", 1)[1].strip() if "REASON=" in text else "model requested review"
    return ModerationDecision(action=action, reason=reason)


def upload_audio(upload_url: str, audio_bytes: bytes) -> None:
    response = requests.request(
        method="PUT",
        url=upload_url,
        headers={"Content-Type": "audio/wav"},
        data=base64.b64decode(base64.b64encode(audio_bytes)),
        timeout=30,
    )
    response.raise_for_status()
