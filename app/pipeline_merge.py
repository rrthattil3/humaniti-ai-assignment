import re
from pathlib import Path
from app.ai.router import analyze
from app.config import MAX_FRAMES
from app.media.ffmpeg import probe_media
from app.utils.log import get_logger
from app.utils.timefmt import to_hhmmss

logger = get_logger(__name__)


def offset_hhmmss(text: str, offset_s: float) -> str:
    def repl(m):
        h, mm, ss = m.group(1), m.group(2), m.group(3) or "00"
        if m.group(3) is None:
            h, mm, ss = "00", h, mm
        total = int(h) * 3600 + int(mm) * 60 + int(ss) + int(offset_s)
        return to_hhmmss(total)
    return re.sub(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b", repl, text or "")


def merge_text_parts(parts: list[dict]) -> dict:
    texts, warns = [], []
    for i, p in enumerate(parts, 1):
        t = (p.get("transcript") or "").strip()
        if t:
            texts.append((f"--- Part {i} ---\n" if len(parts) > 1 else "") + t)
        warns.extend(p.get("warnings", []))
    return {"kind": "text", "transcript": "\n\n".join(texts).strip(), "frames": [], "frame_times": [],
            "warnings": list(dict.fromkeys(warns)), "metadata": {"source": "merged", "parts": len(parts)}}


def _offset_part(ev: dict, offset: float) -> dict:
    ev = {**ev, "transcript": offset_hhmmss(ev.get("transcript", ""), offset)}
    frames = [{**f, "seconds": float(f.get("seconds", 0)) + offset, "time": to_hhmmss(float(f.get("seconds", 0)) + offset)} for f in ev.get("frames", [])]
    ev["frames"], ev["frame_times"] = frames, [f["time"] for f in frames]
    return ev


def _media_ev(item: dict, ws: Path, report, idx: int, total: int, allow_frames: bool):
    from app.pipeline_media import _audio_evidence, _video_evidence
    report(f"Processing part {idx}/{total}...")
    path = Path(item["path"])
    dur = float(probe_media(path).get("duration", 0) or 0)
    if item.get("kind") == "audio":
        ev = _audio_evidence(path, item, report)
    elif not allow_frames:
        report("Skipping video frames per user setting...")
        ev = _audio_evidence(path, item, report)
        ev["warnings"] = list(dict.fromkeys(ev.get("warnings", []) + ["Visual frames were not sent per user setting; transcript-only analysis used."]))
    else:
        ev = _video_evidence(path, item, report)
    return ev, dur


def _merge_media(parts: list[dict], ws: Path, report, allow_frames: bool) -> dict:
    merged_t, merged_f, warns, offset = [], [], [], 0.0
    for i, item in enumerate(parts, 1):
        ev, dur = _media_ev(item, ws, report, i, len(parts), allow_frames)
        ev = _offset_part(ev, offset)
        merged_t.append(f"--- Part {i} ---\n{ev.get('transcript','').strip()}")
        merged_f.extend(ev.get("frames", []))
        warns.extend(ev.get("warnings", []))
        offset += max(dur, 0.0)
    merged_f = _cap_frames(merged_f)
    kind = "video" if any(p.get("kind") == "video" for p in parts) and allow_frames else "text"
    meta = {"source": "merged_media", "parts": len(parts), "total_duration_s": round(offset, 3)}
    return {"kind": kind, "transcript": "\n\n".join(merged_t).strip(), "frames": merged_f,
            "frame_times": [f["time"] for f in merged_f], "warnings": list(dict.fromkeys(warns)), "metadata": meta}


def _cap_frames(frames: list[dict]) -> list[dict]:
    if len(frames) <= MAX_FRAMES:
        return frames
    n = MAX_FRAMES
    picks = [frames[round(i * (len(frames) - 1) / (n - 1))] for i in range(n)]
    return picks


def _analyze_merged(merged: dict, report) -> dict:
    if not merged.get("frames"):
        report("Analyzing transcript evidence...")
        return analyze({**merged, "kind": "text"}, report)
    try:
        report("Analyzing combined transcript and frames...")
        return analyze(merged, report)
    except Exception:
        logger.warning("multimodal failed, falling back to transcript-only")
        report("Multimodal analysis failed; falling back to transcript-only...")
        merged["frames"], merged["frame_times"] = [], []
        merged["warnings"] = list(dict.fromkeys(merged.get("warnings", []) + ["Visual evidence unavailable; analysis used transcript only."]))
        return analyze({**merged, "kind": "text"}, report)


def assess_items(items: list[dict], ws: Path, report, allow_frames: bool = True) -> dict:
    media = [i for i in items if i.get("kind") in {"video", "audio"}]
    texts = [i for i in items if i.get("kind") == "text"]
    if not media:
        report("Analyzing transcript evidence...")
        return analyze(merge_text_parts(texts), report)
    merged = _merge_media(media, ws, report, allow_frames)
    if texts:
        extra = merge_text_parts(texts)
        merged["transcript"] = (merged.get("transcript", "") + "\n\n--- Additional text ---\n" + extra.get("transcript", "")).strip()
        merged["warnings"] = list(dict.fromkeys(merged.get("warnings", []) + extra.get("warnings", [])))
    return _analyze_merged(merged, report)
