from pathlib import Path
from urllib.parse import urlparse

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}
TEXT_EXTS = {".txt", ".vtt", ".srt"}


def is_url(value: str) -> bool:
    try:
        p = urlparse((value or "").strip())
        return p.scheme in {"http", "https"} and bool(p.netloc)
    except Exception:
        return False


def file_kind(path: Path) -> str:
    ext = Path(path).suffix.lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in TEXT_EXTS:
        return "text"
    return "unknown"


def check_upload_size(path: Path, max_mb: int) -> None:
    size_mb = Path(path).stat().st_size / (1024 * 1024)
    if size_mb > max_mb:
        raise ValueError(f"File too large: {size_mb:.1f}MB > {max_mb}MB limit.")


def check_text_size(text: str, max_bytes: int) -> str:
    raw = (text or "").encode("utf-8", errors="ignore")
    if len(raw) > max_bytes:
        raise ValueError(f"Text too large: {len(raw)} bytes > {max_bytes} limit.")
    return text


def require_existing(path: Path) -> Path:
    p = Path(path)
    if not p.exists() or not p.is_file():
        raise ValueError(f"File not found: {p}")
    return p
