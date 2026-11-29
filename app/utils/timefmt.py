import re


def to_hhmmss(seconds: float) -> str:
    total = max(0, int(float(seconds or 0)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def normalize_moment(text: str) -> str:
    raw = str(text or "").strip()
    m = re.search(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", raw)
    if m:
        h, mm, ss = (m.group(1), m.group(2), m.group(3))
        if ss is None:
            h, mm, ss = "00", h, mm
        return f"{int(h):02d}:{int(mm):02d}:{int(ss):02d}"
    return to_hhmmss(int(raw)) if raw.isdigit() else (raw or "unknown")


def ensure_moment_line(item) -> str:
    if isinstance(item, dict):
        t = normalize_moment(item.get("time", item.get("timestamp", "")))
        obs = str(item.get("observation", item.get("note", ""))).strip()
        return f"{t} - {obs}" if obs else t
    return str(item or "").strip()
