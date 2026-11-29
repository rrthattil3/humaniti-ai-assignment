from pathlib import Path
from app.utils.timefmt import to_hhmmss
from app.media.ffmpeg import extract_frame, probe_media
from app.utils.log import get_logger

logger = get_logger(__name__)


def candidate_times(duration: float, every_s: int) -> list[float]:
    if duration <= 0:
        return [0.0]
    return [float(t) for t in range(0, int(duration) + 1, max(1, every_s))]


def uniform_times(duration: float, max_frames: int) -> list[float]:
    n = max(1, max_frames)
    if n == 1 or duration <= 0:
        return [0.0]
    return [min(duration, (duration * i) / (n - 1)) for i in range(n)]


def pick_times(duration: float, every_s: int, max_frames: int) -> list[float]:
    times = candidate_times(duration, every_s)
    if len(times) > max_frames:
        times = uniform_times(duration, max_frames)
    limit = max(0.0, duration - 0.25) if duration > 0 else 0.0
    return [round(min(limit, max(0.0, t)), 3) for t in times]


def _extract_one(src: Path, workspace: Path, i: int, ts: float) -> dict | None:
    out = workspace / f"frame-{i:02d}.jpg"
    try:
        extract_frame(src, out, ts)
        return {"path": out, "seconds": ts, "time": to_hhmmss(ts)}
    except Exception:
        logger.warning("frame extraction skipped index=%s ts=%s", i, ts)
        return None


def extract_frames(src: Path, workspace: Path, every_s: int, max_frames: int) -> list[dict]:
    duration = float(probe_media(src).get("duration", 0) or 0)
    times = pick_times(duration, every_s, max_frames)
    frames = [f for i, ts in enumerate(times, 1) if (f := _extract_one(src, workspace, i, ts))]
    if not frames:
        raise ValueError("Failed to extract any video frames.")
    return frames
