from pathlib import Path
from app.ai.router import analyze, transcribe
from app.config import FRAME_EVERY_S, MAX_FRAMES
from app.media.ffmpeg import extract_audio, probe_media
from app.media.frames import extract_frames
from app.utils.log import get_logger

logger = get_logger(__name__)


def _meta(path: Path, base: dict, extra: dict) -> dict:
    probe = probe_media(path) if Path(path).exists() else {}
    return {**base, **probe, **extra}


def _transcribe_audio(path: Path, report) -> dict:
    report("Extracting diarized transcript...")
    out = transcribe(path, report)
    if not (out.get("text") or "").strip():
        raise ValueError("Transcription returned no text.")
    return out


def _audio_evidence(path: Path, evidence: dict, report) -> dict:
    audio = path if evidence["kind"] == "audio" else extract_audio(path, path.with_name("audio.m4a"))
    tr = _transcribe_audio(audio, report)
    warns = [tr["warning"]] if tr.get("warning") else []
    warns.append("Audio tone/prosody not observable beyond transcript evidence.")
    meta = _meta(path, evidence.get("metadata", {}), {"modality": "audio"})
    return {"kind": "text", "transcript": tr["text"], "frames": [], "frame_times": [], "warnings": warns, "metadata": meta}


def _video_evidence(path: Path, evidence: dict, report) -> dict:
    audio = extract_audio(path, path.with_name("audio.m4a"))
    tr = _transcribe_audio(audio, report)
    report("Extracting video frames...")
    frames = extract_frames(path, path.parent, FRAME_EVERY_S, MAX_FRAMES)
    warns = [tr["warning"]] if tr.get("warning") else []
    meta = _meta(path, evidence.get("metadata", {}), {"modality": "video", "frame_every_s": FRAME_EVERY_S, "max_frames": MAX_FRAMES})
    return {"kind": "video", "transcript": tr["text"], "frames": frames, "frame_times": [f["time"] for f in frames], "warnings": warns, "metadata": meta}


def assess_media(evidence: dict, workspace: Path, report) -> dict:
    path = Path(evidence["path"])
    if evidence.get("kind") == "audio":
        report("Analyzing transcript evidence...")
        return analyze(_audio_evidence(path, evidence, report), report)
    ev = _video_evidence(path, evidence, report)
    try:
        report("Analyzing transcript and frames...")
        return analyze(ev, report)
    except Exception:
        logger.warning("multimodal failed, falling back to transcript-only")
        report("Multimodal analysis failed; falling back to transcript-only...")
        ev["frames"], ev["frame_times"] = [], []
        ev["warnings"] = ev.get("warnings", []) + ["Visual evidence unavailable; analysis used transcript only."]
        return analyze(ev, report)
