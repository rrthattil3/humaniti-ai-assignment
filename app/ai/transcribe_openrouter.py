import time
from pathlib import Path

from app.ai.common import err_code, is_retryable
from app.config import (
    OPENROUTER_APP_NAME,
    OPENROUTER_BASE_URL,
    OPENROUTER_SITE_URL,
    get_api_key,
    openrouter_transcribe_models,
)
from app.utils.log import get_logger
from app.utils.timefmt import to_hhmmss

logger = get_logger(__name__)
WARN = "Speaker labels unavailable or unverified in OpenRouter fallback."


def _headers() -> dict[str, str]:
    h = {}
    if OPENROUTER_SITE_URL:
        h["HTTP-Referer"] = OPENROUTER_SITE_URL
    if OPENROUTER_APP_NAME:
        h["X-Title"] = OPENROUTER_APP_NAME
    return h


def _client():
    from openai import OpenAI

    return OpenAI(
        api_key=get_api_key("openrouter"),
        base_url=OPENROUTER_BASE_URL,
        default_headers=_headers(),
    )


def _format_segments(segments) -> str:
    lines = []
    for seg in segments or []:
        start = getattr(seg, "start", None)
        if start is None and isinstance(seg, dict):
            start = seg.get("start", 0)
        text = getattr(seg, "text", None)
        if text is None and isinstance(seg, dict):
            text = seg.get("text", "")
        text = str(text or "").strip()
        if text:
            lines.append(f"[{to_hhmmss(start or 0)}] {text}")
    return "\n".join(lines).strip()


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("OpenRouter authentication failed. Check OPENROUTER_API_KEY.") from err


def _call_model(client, model: str, name: str, data: bytes, report) -> dict:
    logger.info("openrouter transcribe model=%s unverified=true", model)
    report and report(f"Transcribing with OpenRouter ({model}, unverified)...")
    resp = client.audio.transcriptions.create(
        file=(name, data),
        model=model,
        response_format="verbose_json",
    )
    text = _format_segments(getattr(resp, "segments", None))
    text = text or str(getattr(resp, "text", "") or "").strip()
    return {"text": text, "diarized": False, "warning": WARN, "provider": "openrouter"}


def transcribe(path: Path, report=None) -> dict:
    client = _client()
    name = Path(path).name
    data = Path(path).read_bytes()
    last = None
    for model in openrouter_transcribe_models():
        try:
            return _call_model(client, model, name, data, report)
        except Exception as e:
            last = e
            _raise_if_auth(e)
            retry = is_retryable(e)
            logger.warning("openrouter transcribe failed model=%s code=%s retry=%s", model, err_code(e), retry)
            if not retry:
                raise
            time.sleep(1)
    raise last if last else ValueError("OpenRouter transcription failed.")
