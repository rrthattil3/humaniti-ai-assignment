from pathlib import Path
from urllib.parse import urlparse
from app.utils.log import get_logger

logger = get_logger(__name__)


def is_youtube(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return "youtube.com" in host or "youtu.be" in host


def is_google_drive(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return "drive.google.com" in host or "docs.google.com" in host


def download_media(url: str, workspace: Path) -> Path:
    import yt_dlp
    logger.info("download start source=link")
    out_tpl = str(workspace / "download.%(ext)s")
    opts = {"outtmpl": out_tpl, "quiet": True, "noplaylist": True,
            "format": "mp4/bestaudio/best"}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        name = ydl.prepare_filename(info)
    path = Path(name)
    if not path.exists():
        raise ValueError("Download completed but file was not found.")
    logger.info("download done name=%s", path.name)
    return path
