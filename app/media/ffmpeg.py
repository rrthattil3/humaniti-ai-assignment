import json
import subprocess
from pathlib import Path
from app.utils.log import get_logger

logger = get_logger(__name__)


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    logger.info("cmd %s", cmd[0])
    p = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if p.returncode != 0:
        logger.error("cmd failed %s", cmd[0])
        raise RuntimeError((p.stderr or p.stdout or "Command failed")[-400:])
    return p


def probe_media(path: Path) -> dict:
    cmd = ["ffprobe", "-v", "error", "-show_entries",
           "format=duration,size,format_name", "-of", "json", str(path)]
    out = run_cmd(cmd)
    fmt = json.loads(out.stdout or "{}").get("format", {})
    return {"duration": float(fmt.get("duration", 0) or 0),
            "size": int(fmt.get("size", 0) or 0),
            "format": fmt.get("format_name", "")}


def extract_audio(src: Path, out: Path) -> Path:
    cmd = ["ffmpeg", "-y", "-i", str(src), "-vn",
           "-c:a", "aac", "-b:a", "48k", "-ac", "1", str(out)]
    run_cmd(cmd)
    return out


def extract_frame(src: Path, out: Path, ts: float) -> Path:
    cmd = ["ffmpeg", "-y", "-ss", str(max(0, ts)), "-i", str(src),
           "-frames:v", "1", "-q:v", "3", str(out)]
    run_cmd(cmd)
    return out
