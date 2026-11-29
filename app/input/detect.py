from pathlib import Path
from app.utils.validate import file_kind, is_url


def to_path(value):
    if value is None:
        return None
    if isinstance(value, (str, Path)):
        return Path(value)
    return Path(getattr(value, "name", value))


def looks_like_text_url(url: str) -> bool:
    return url.lower().split("?")[0].endswith((".txt", ".vtt", ".srt"))


def _upload_source(video_file) -> dict:
    path = to_path(video_file)
    kind = file_kind(path)
    if kind == "unknown":
        raise ValueError("Unsupported upload type.")
    return {"kind": kind, "path": path, "source": "upload"}


def detect_source(video_file, text_file, link: str, pasted: str) -> dict:
    link, pasted = (link or "").strip(), (pasted or "").strip()
    if video_file:
        return _upload_source(video_file)
    if text_file:
        path = to_path(text_file)
        if file_kind(path) != "text":
            raise ValueError("Text file must be .txt, .vtt, or .srt.")
        return {"kind": "text", "path": path, "source": "text_file"}
    if link and is_url(link):
        kind = "text_url" if looks_like_text_url(link) else "link"
        return {"kind": kind, "url": link, "source": "link"}
    if pasted:
        return {"kind": "text", "text": pasted, "source": "pasted"}
    raise ValueError("Provide an upload, link, or transcript text.")
