from pathlib import Path
from app.input.text import parse_srt, parse_vtt
from app.utils.log import get_logger

logger = get_logger(__name__)


def _caption_opts(workspace: Path) -> dict:
    return {"skip_download": True, "quiet": True, "noplaylist": True,
            "writesubtitles": True, "writeautomaticsub": True,
            "subtitleslangs": ["en", "hi", "ml", "en.*", "hi.*", "ml.*"],
            "subtitlesformat": "vtt/srt/best", "outtmpl": str(workspace / "cap.%(ext)s")}


def _read_caption(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    return parse_vtt(raw) if path.suffix.lower() == ".vtt" else parse_srt(raw)


def fetch_youtube_transcript(url: str, workspace: Path) -> str | None:
    import yt_dlp
    logger.info("youtube captions attempt")
    try:
        with yt_dlp.YoutubeDL(_caption_opts(workspace)) as ydl:
            ydl.extract_info(url, download=True)
    except Exception:
        logger.info("youtube captions unavailable")
        return None
    files = sorted(workspace.glob("cap.*.vtt")) + sorted(workspace.glob("cap.*.srt"))
    for path in files:
        text = _read_caption(path).strip()
        if text:
            logger.info("youtube captions found")
            return text
    return None
