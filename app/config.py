import os
from pathlib import Path

LABELS = ["Poor", "Average", "Good", "Excellent"]
API_ENVS = {
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}


def load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        _set_env_line(line.strip())


def _set_env_line(line: str) -> None:
    if not line or line.startswith("#") or "=" not in line:
        return
    k, v = line.split("=", 1)
    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_dotenv()


def env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


ANALYZE_PROVIDER = env("ANALYZE_PROVIDER", "auto").lower()
TRANSCRIBE_PROVIDER = env("TRANSCRIBE_PROVIDER", "auto").lower()
GEMINI_ANALYZE_MODEL = env("GEMINI_ANALYZE_MODEL", "gemini-3.5-flash")
GEMINI_TRANSCRIBE_MODEL = env("GEMINI_TRANSCRIBE_MODEL", "gemini-3.5-transcribe")
GEMINI_ANALYZE_FALLBACK_MODELS = env("GEMINI_ANALYZE_FALLBACK_MODELS", "gemini-2.5-flash,gemini-2.0-flash")
GEMINI_TRANSCRIBE_FALLBACK_MODELS = env("GEMINI_TRANSCRIBE_FALLBACK_MODELS", "gemini-2.5-flash")
GROQ_TRANSCRIBE_MODEL = env("GROQ_TRANSCRIBE_MODEL", "whisper-large-v3-turbo")
GROQ_TRANSCRIBE_FALLBACK_MODELS = env("GROQ_TRANSCRIBE_FALLBACK_MODELS", "whisper-large-v3")
GROQ_ANALYZE_MODEL = env("GROQ_ANALYZE_MODEL", "llama-3.3-70b-versatile")
GROQ_ANALYZE_FALLBACK_MODELS = env("GROQ_ANALYZE_FALLBACK_MODELS", "llama-3.1-8b-instant")
OPENROUTER_BASE_URL = env("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OPENROUTER_SITE_URL = env("OPENROUTER_SITE_URL", "")
OPENROUTER_APP_NAME = env("OPENROUTER_APP_NAME", "8x8 Class Quality Assessment")
OPENROUTER_TRANSCRIBE_MODEL = env("OPENROUTER_TRANSCRIBE_MODEL", "openai/gpt-4o-mini-transcribe")
OPENROUTER_TRANSCRIBE_FALLBACK_MODELS = env("OPENROUTER_TRANSCRIBE_FALLBACK_MODELS", "")
OPENROUTER_ANALYZE_MODEL = env("OPENROUTER_ANALYZE_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
OPENROUTER_ANALYZE_FALLBACK_MODELS = env("OPENROUTER_ANALYZE_FALLBACK_MODELS", "google/gemma-3-27b-it:free")
FRAME_EVERY_S = max(1, env_int("FRAME_EVERY_S", 10))
MAX_FRAMES = max(1, env_int("MAX_FRAMES", 30))
MAX_UPLOAD_MB = max(1, env_int("MAX_UPLOAD_MB", 500))
MAX_TEXT_BYTES = max(1, env_int("MAX_TEXT_BYTES", 200000))
TEMP_ROOT = Path(env("TEMP_ROOT", "/tmp/opencode")) / "classqa"
LOG_LEVEL = env("LOG_LEVEL", "INFO").upper()


def get_api_key(provider: str) -> str:
    name = API_ENVS.get(provider, "")
    key = os.getenv(name, "").strip() if name else ""
    if not key:
        raise ValueError(f"Set {name} to use {provider}.")
    return key


def has_key(provider: str) -> bool:
    name = API_ENVS.get(provider, "")
    return bool(os.getenv(name, "").strip()) if name else False


def ensure_temp_root() -> Path:
    TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    return TEMP_ROOT


def _candidates(primary: str, fallbacks: str) -> list[str]:
    out, seen = [], set()
    for name in [primary, *fallbacks.split(",")]:
        n = name.strip()
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def gemini_analyze_models() -> list[str]:
    return _candidates(GEMINI_ANALYZE_MODEL, GEMINI_ANALYZE_FALLBACK_MODELS)


def gemini_transcribe_models() -> list[str]:
    return _candidates(GEMINI_TRANSCRIBE_MODEL, GEMINI_TRANSCRIBE_FALLBACK_MODELS)


def groq_analyze_models() -> list[str]:
    return _candidates(GROQ_ANALYZE_MODEL, GROQ_ANALYZE_FALLBACK_MODELS)


def groq_transcribe_models() -> list[str]:
    return _candidates(GROQ_TRANSCRIBE_MODEL, GROQ_TRANSCRIBE_FALLBACK_MODELS)


def openrouter_analyze_models() -> list[str]:
    return _candidates(OPENROUTER_ANALYZE_MODEL, OPENROUTER_ANALYZE_FALLBACK_MODELS)


def openrouter_transcribe_models() -> list[str]:
    return _candidates(OPENROUTER_TRANSCRIBE_MODEL, OPENROUTER_TRANSCRIBE_FALLBACK_MODELS)
