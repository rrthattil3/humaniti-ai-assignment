import time

from app.ai.common import err_code, is_retryable, parse_json
from app.ai.prompts import build_prompt
from app.config import (
    OPENROUTER_APP_NAME,
    OPENROUTER_BASE_URL,
    OPENROUTER_SITE_URL,
    get_api_key,
    openrouter_analyze_models,
)
from app.utils.log import get_logger

logger = get_logger(__name__)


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


def _raise_if_auth(err: Exception) -> None:
    if err_code(err) in {401, 403}:
        raise ValueError("OpenRouter authentication failed. Check OPENROUTER_API_KEY.") from err


def _call_model(client, model: str, prompt: str, report) -> dict:
    logger.info("openrouter analyze model=%s", model)
    report and report(f"Analyzing with OpenRouter ({model})...")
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
    for model in openrouter_analyze_models():
        try:
            return _call_model(client, model, prompt, report)
        except Exception as e:
            last = e
            _raise_if_auth(e)
            retry = is_retryable(e)
            logger.warning("openrouter analyze failed model=%s code=%s retry=%s", model, err_code(e), retry)
            if not retry:
                raise
            time.sleep(1)
    raise last if last else ValueError("OpenRouter analysis failed.")
