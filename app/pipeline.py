from pathlib import Path
from app.config import MAX_UPLOAD_MB
from app.input.detect import to_path
from app.input.links import download_media, is_youtube
from app.input.text import fetch_text_url, load_text_input
from app.input.youtube import fetch_youtube_transcript
from app.media.cleanup import make_workspace, remove_workspace
from app.output.format import format_result
from app.utils.log import get_logger
from app.utils.validate import check_upload_size, file_kind, is_url

logger = get_logger(__name__)


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _require_text(text: str) -> str:
    if not (text or "").strip():
        raise ValueError("No transcript text found in the provided input.")
    return text.strip()


def _text_ev(text: str, source: str, warnings=None) -> dict:
    return {"kind": "text", "transcript": _require_text(text), "metadata": {"source": source},
            "frames": [], "frame_times": [], "warnings": warnings or []}


def _copy(src: Path, ws: Path) -> Path:
    dst = ws / src.name
    dst.write_bytes(Path(src).read_bytes())
    return dst


def _media_item(path: Path, source: str) -> dict:
    check_upload_size(path, MAX_UPLOAD_MB)
    kind = file_kind(path)
    if kind == "unknown":
        raise ValueError("Unsupported media type.")
    return {"kind": kind, "path": path, "metadata": {"source": source}}


def _link_item(url: str, ws: Path, report) -> dict:
    url = url.strip()
    if not is_url(url):
        raise ValueError(f"Invalid URL: {url}")
    if url.lower().split("?")[0].endswith((".txt", ".vtt", ".srt")):
        report("Fetching transcript URL...")
        return _text_ev(fetch_text_url(url), "text_url")
    if is_youtube(url):
        report("Checking YouTube captions...")
        text = fetch_youtube_transcript(url, ws)
        if text:
            return _text_ev(text, "youtube_captions", ["Audio/visual evidence not observable from YouTube captions-only path."])
    report("Downloading media link...")
    return _media_item(download_media(url, ws), "link")


def _collect(video, text_file, links, pasted, ws, report) -> list[dict]:
    items = []
    for v in _as_list(video):
        report("Preparing uploaded file...")
        items.append(_media_item(_copy(to_path(v), ws), "upload"))
    for t in _as_list(text_file):
        report("Reading transcript text...")
        items.append(_text_ev(load_text_input(to_path(t), ""), "text_file"))
    link_items = links if isinstance(links, (list, tuple)) else str(links or "").replace(",", "\n").splitlines()
    for line in link_items:
        if str(line).strip():
            items.append(_link_item(str(line).strip(), ws, report))
    if str(pasted or "").strip():
        report("Reading pasted transcript...")
        items.append(_text_ev(load_text_input(None, pasted), "pasted"))
    if not items:
        raise ValueError("Provide an upload, link, or transcript text.")
    return items


def run_assessment(video, text_file, link, pasted, report=None, allow_frames=True) -> dict:
    ws = make_workspace()
    logger.info("workspace=%s allow_frames=%s", ws.name, allow_frames)
    say = report or (lambda *_: None)
    try:
        items = _collect(video, text_file, link, pasted, ws, say)
        from app.pipeline_merge import assess_items
        return format_result(assess_items(items, ws, say, allow_frames=allow_frames))
    finally:
        remove_workspace(ws)
        logger.info("workspace cleaned=%s", ws.name)
