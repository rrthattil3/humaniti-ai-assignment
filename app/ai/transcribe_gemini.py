import time
from pathlib import Path
from app.ai.common import err_code, is_retryable
from app.config import gemini_transcribe_models, get_api_key
from app.utils.log import get_logger

logger = get_logger(__name__)
PROMPT = """Transcribe this class recording. Return a diarized transcript.
Include speaker labels (Speaker 1, Speaker 2, etc.) and timestamps [HH:MM:SS].
Preserve English/Hindi/Malayalam/mixed speech as heard. Return plain text only."""


def _client():
    from google import genai
    return genai.Client(api_key=get_api_key("gemini"))


def _wait_active(client, file_obj, report=None):
    for i in range(150):
        f = client.files.get(name=file_obj.name)
        state = str(getattr(f, "state", "ACTIVE")).upper()
        if "ACTIVE" in state and "INACTIVE" not in state:
            return f
        if "FAILED" in state:
            raise ValueError("Gemini transcription file processing failed.")
        report and report(f"Waiting for transcription file ({i+1}/150)...")
        time.sleep(2)
    raise ValueError("Timed out waiting for Gemini transcription.")


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("Gemini authentication failed. Check GEMINI_API_KEY.") from err


def _call_model(client, model: str, up, report) -> dict:
    logger.info("gemini transcribe model=%s", model)
    report and report(f"Transcribing with Gemini ({model})...")
    resp = client.models.generate_content(model=model, contents=[PROMPT, up])
    text = (getattr(resp, "text", "") or "").strip()
    return {"text": text, "diarized": True, "warning": None, "provider": "gemini"}


def transcribe(path: Path, report=None) -> dict:
    from google.genai import errors
    client = _client()
    up = _wait_active(client, client.files.upload(file=str(path)), report)
    last = None
    try:
        for model in gemini_transcribe_models():
            try:
                return _call_model(client, model, up, report)
            except Exception as e:
                last = e
                _raise_if_auth(e)
                retry = is_retryable(e) or isinstance(e, errors.ServerError)
                logger.warning("gemini transcribe failed model=%s code=%s retry=%s", model, err_code(e), retry)
                if not retry:
                    raise
                time.sleep(1)
    finally:
        try:
            client.files.delete(name=up.name)
        except Exception:
            logger.warning("gemini upload delete failed")
    raise last if last else ValueError("Gemini transcription failed.")
