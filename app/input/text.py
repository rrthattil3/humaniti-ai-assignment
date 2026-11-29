import re
from pathlib import Path
from urllib.request import urlopen
from app.config import MAX_TEXT_BYTES
from app.utils.validate import check_text_size


def read_text_file(path: Path) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def parse_vtt(content: str) -> str:
    lines = []
    for line in (content or "").replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if not s or s == "WEBVTT" or "-->" in s or s.isdigit() or s.startswith("NOTE"):
            continue
        lines.append(re.sub("<[^>]+>", "", s))
    return "\n".join(lines).strip()


def parse_srt(content: str) -> str:
    return parse_vtt("WEBVTT\n\n" + (content or ""))


def load_text_input(path: Path | None, pasted: str) -> str:
    if pasted and str(pasted).strip():
        return check_text_size(str(pasted).strip(), MAX_TEXT_BYTES)
    if path and Path(path).exists():
        raw = read_text_file(Path(path))
        ext = Path(path).suffix.lower()
        text = parse_vtt(raw) if ext == ".vtt" else parse_srt(raw) if ext == ".srt" else raw.strip()
        return check_text_size(text, MAX_TEXT_BYTES)
    return ""


def fetch_text_url(url: str) -> str:
    with urlopen(url, timeout=30) as resp:
        data = resp.read(MAX_TEXT_BYTES + 1)
    if len(data) > MAX_TEXT_BYTES:
        raise ValueError("Transcript URL content is too large.")
    text = data.decode("utf-8", errors="ignore")
    if "WEBVTT" in text[:200]:
        return check_text_size(parse_vtt(text), MAX_TEXT_BYTES)
    return check_text_size(re.sub(r"<[^>]+>", " ", text).strip(), MAX_TEXT_BYTES)
