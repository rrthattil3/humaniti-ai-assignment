import time

from app.ai.common import err_code, is_retryable, parse_json
from app.ai.prompts import build_prompt
from app.config import get_api_key, groq_analyze_models
from app.utils.log import get_logger

logger = get_logger(__name__)


def _client():
    from groq import Groq

    return Groq(api_key=get_api_key("groq"))


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("Groq authentication failed. Check GROQ_API_KEY.") from err


def _call_model(client, model: str, prompt: str, report) -> dict:
    logger.info("groq analyze model=%s", model)
    report and report(f"Analyzing with Groq ({model})...")
    resp = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    text = resp.choices[0].message.content or ""
    return parse_json(text)


def analyze(evidence: dict, report=None) -> dict:
    prompt = build_prompt(evidence)
    client = _client()
    last = None
    for model in groq_analyze_models():
        try:
            return _call_model(client, model, prompt, report)
        except Exception as e:
            last = e
            _raise_if_auth(e)
            retry = is_retryable(e)
            logger.warning("groq analyze failed model=%s code=%s retry=%s", model, err_code(e), retry)
            if not retry:
                raise
            time.sleep(1)
    raise last if last else ValueError("Groq analysis failed.")
