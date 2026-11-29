import time
from pathlib import Path

from app.ai.common import err_code, is_retryable
from app.config import get_api_key, groq_transcribe_models
from app.utils.log import get_logger
from app.utils.timefmt import to_hhmmss

logger = get_logger(__name__)
WARN = "Speaker labels unavailable in fallback."


def _client():
    from groq import Groq

    return Groq(api_key=get_api_key("groq"))


def _format_segments(segments) -> str:
    lines = []
    for seg in segments or []:
        t = to_hhmmss(getattr(seg, "start", 0) or seg.get("start", 0))
        text = str(getattr(seg, "text", "") or seg.get("text", "")).strip()
        if text:
            lines.append(f"[{t}] {text}")
    return "\n".join(lines).strip()


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("Groq authentication failed. Check GROQ_API_KEY.") from err


def _call_model(client, model: str, name: str, data: bytes, report) -> dict:
    logger.info("groq transcribe model=%s", model)
    report and report(f"Transcribing with Groq ({model})...")
    resp = client.audio.transcriptions.create(
        file=(name, data),
        model=model,
        response_format="verbose_json",
    )
    text = _format_segments(getattr(resp, "segments", None))
    text = text or str(getattr(resp, "text", "") or "").strip()
    return {"text": text, "diarized": False, "warning": WARN, "provider": "groq"}


def transcribe(path: Path, report=None) -> dict:
    client = _client()
    name = Path(path).name
    data = Path(path).read_bytes()
    last = None
    for model in groq_transcribe_models():
        try:
            return _call_model(client, model, name, data, report)
        except Exception as e:
            last = e
            _raise_if_auth(e)
            retry = is_retryable(e)
            logger.warning("groq transcribe failed model=%s code=%s retry=%s", model, err_code(e), retry)
            if not retry:
                raise
            time.sleep(1)
    raise last if last else ValueError("Groq transcription failed.")
