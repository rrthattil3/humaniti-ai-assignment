from app.ai.common import is_retryable
from app.config import ANALYZE_PROVIDER, TRANSCRIBE_PROVIDER, has_key
from app.utils.log import get_logger

logger = get_logger(__name__)

PROVIDERS = ["gemini", "groq", "openrouter"]
MULTIMODAL_ANALYZE = {"gemini"}
MODULES = {
    "gemini": ("app.ai.transcribe_gemini", "app.ai.analyze_gemini"),
    "groq": ("app.ai.transcribe_groq", "app.ai.analyze_groq"),
    "openrouter": ("app.ai.transcribe_openrouter", "app.ai.analyze_openrouter"),
}


def _provider_pref(kind: str) -> str:
    return TRANSCRIBE_PROVIDER if kind == "transcribe" else ANALYZE_PROVIDER


def _order(kind: str, multimodal: bool) -> list[str]:
    pref = _provider_pref(kind)
    allowed = [p for p in PROVIDERS if not (kind == "analyze" and multimodal) or p in MULTIMODAL_ANALYZE]
    if pref in allowed:
        return [pref]
    if pref in PROVIDERS and pref not in allowed:
        logger.warning("%s provider=%s unavailable for multimodal; using multimodal-capable providers", kind, pref)
    keyed = [p for p in allowed if has_key(p)]
    return keyed or allowed


def _call(name: str, kind: str, evidence, report):
    mod_path = MODULES[name][0 if kind == "transcribe" else 1]
    from importlib import import_module

    mod = import_module(mod_path)
    fn = mod.transcribe if kind == "transcribe" else mod.analyze
    return fn(evidence, report)


def _run(kind: str, evidence, report, multimodal=False):
    errors = []
    for name in _order(kind, multimodal):
        if not has_key(name):
            errors.append(f"{name}: missing API key")
            continue
        try:
            logger.info("%s provider=%s", kind, name)
            report and report(f"Using {name} for {kind}...")
            return _call(name, kind, evidence, report)
        except Exception as e:
            logger.warning("%s failed provider=%s retryable=%s", kind, name, is_retryable(e))
            errors.append(f"{name}: unavailable")
            if not is_retryable(e) and len(_order(kind, multimodal)) == 1:
                raise
    raise ValueError(f"All {kind} providers failed: {'; '.join(errors)}")


def transcribe(path, report=None) -> dict:
    return _run("transcribe", path, report)


def analyze(evidence: dict, report=None) -> dict:
    mm = bool(evidence.get("frames"))
    return _run("analyze", evidence, report, multimodal=mm)
