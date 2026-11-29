import time
from pathlib import Path
from app.ai.common import err_code, is_retryable, parse_json
from app.ai.prompts import build_prompt
from app.config import gemini_analyze_models, get_api_key
from app.utils.log import get_logger

logger = get_logger(__name__)


def _client():
    from google import genai
    return genai.Client(api_key=get_api_key("gemini"))


def _image_part(path: Path, types):
    data = Path(path).read_bytes()
    return types.Part.from_bytes(data=data, mime_type="image/jpeg")


def _contents(evidence: dict, types):
    parts = [types.Part.from_text(text=build_prompt(evidence))]
    for frame in evidence.get("frames", []):
        parts.append(types.Part.from_text(text=f"Frame at {frame.get('time', 'unknown')}"))
        parts.append(_image_part(frame["path"], types))
    return parts


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("Gemini authentication failed. Check GEMINI_API_KEY.") from err


def _call_model(client, model: str, contents, report) -> dict:
    from google.genai import types
    logger.info("gemini analyze model=%s", model)
    report and report(f"Analyzing with Gemini ({model})...")
    cfg = types.GenerateContentConfig(temperature=0.1)
    resp = client.models.generate_content(model=model, contents=contents, config=cfg)
    return parse_json(getattr(resp, "text", "") or "")


def analyze(evidence: dict, report=None) -> dict:
    from google.genai import errors, types
    client = _client()
    contents = _contents(evidence, types)
    last = None
    for model in gemini_analyze_models():
        try:
            return _call_model(client, model, contents, report)
        except Exception as e:
            last = e
            _raise_if_auth(e)
            retry = is_retryable(e) or isinstance(e, errors.ServerError)
            logger.warning("gemini analyze failed model=%s code=%s retry=%s", model, err_code(e), retry)
            if not retry:
                raise
            time.sleep(1)
    raise last if last else ValueError("Gemini analysis failed.")
