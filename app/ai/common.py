import json


def parse_json(text: str) -> dict:
    raw = (text or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON.")
    return json.loads(raw[start:end + 1])


def err_code(err: Exception) -> int | None:
    code = getattr(err, "code", None) or getattr(err, "status_code", None)
    try:
        return int(code) if code is not None else None
    except Exception:
        return None


def is_retryable(err: Exception) -> bool:
    code = err_code(err)
    msg = str(err).lower()
    if code in {404, 429, 500, 503, 504}:
        return True
    hints = ["429", "500", "503", "504", "404", "overloaded", "unavailable",
             "rate", "not found", "not supported", "model"]
    return any(x in msg for x in hints)
