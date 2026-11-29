import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st


def _load_streamlit_secrets() -> None:
    try:
        for k, v in st.secrets.items():
            if isinstance(v, str):
                os.environ.setdefault(k, v)
    except Exception:
        pass


_load_streamlit_secrets()

from app.config import ensure_temp_root
from app.pipeline import run_assessment
from app.utils.log import setup_logging

setup_logging()


def _save_one(upload) -> str | None:
    if not upload:
        return None
    suffix = Path(upload.name).suffix
    fd, name = tempfile.mkstemp(suffix=suffix, dir=str(ensure_temp_root()))
    with open(fd, "wb") as f:
        f.write(upload.getbuffer())
    return name


def _save_uploads(uploads) -> list[str]:
    items = uploads if isinstance(uploads, list) else ([uploads] if uploads else [])
    return [p for p in (_save_one(u) for u in items) if p]


def _cleanup(paths: list[str]) -> None:
    for p in paths:
        try:
            p and Path(p).exists() and Path(p).unlink()
        except Exception:
            pass


def _section(title: str, items: list[str]) -> None:
    st.markdown(f"### {title}")
    for item in items:
        st.write(f"- {item}")


def _render(result: dict) -> None:
    st.subheader(f"Quality: {result['quality_label']}")
    _section("Reasons", result.get("reasons", []))
    _section("Notable timestamps/moments", result.get("notable_moments", []))
    _section("Possible improvements", result.get("possible_improvements", []))


def _init_state() -> None:
    st.session_state.setdefault("processing", False)
    st.session_state.setdefault("job", None)
    st.session_state.setdefault("job_result", None)
    st.session_state.setdefault("job_error", None)
    st.session_state.setdefault("job_paths", [])


def _reset_job(clean_files: bool = True) -> None:
    paths = st.session_state.get("job_paths", [])
    st.session_state.processing = False
    st.session_state.job = None
    st.session_state.job_result = None
    st.session_state.job_error = None
    st.session_state.job_paths = []
    if clean_files:
        _cleanup(paths)


def _job_target(args: dict, box: dict) -> None:
    try:
        box["result"] = run_assessment(
            args["videos"], args["texts"], args["links"], args["pasted"],
            report=lambda *_: None, allow_frames=args["allow_frames"],
        )
    except Exception as e:
        box["error"] = e
    finally:
        box["done"] = True


def _start_job(videos, text_files, links, pasted, allow_frames) -> None:
    video_paths = _save_uploads(videos)
    text_paths = _save_uploads(text_files)
    box = {"done": False, "result": None, "error": None}
    args = {
        "videos": video_paths, "texts": text_paths,
        "links": links, "pasted": pasted, "allow_frames": allow_frames,
    }
    thread = threading.Thread(target=_job_target, args=(args, box), daemon=True)
    st.session_state.job = {"thread": thread, "box": box}
    st.session_state.job_result = None
    st.session_state.job_error = None
    st.session_state.job_paths = video_paths + text_paths
    st.session_state.processing = True
    thread.start()


def _show_error(err: Exception) -> None:
    msg = str(err)
    if isinstance(err, ValueError) and "providers failed" in msg.lower():
        st.error("All models busy. Please try again later.")
    elif isinstance(err, ValueError):
        st.error(msg)
    else:
        st.error("Something went wrong. Please try again.")


@st.fragment(run_every="0.5s")
def _poll_job() -> None:
    job = st.session_state.get("job")
    if not job:
        return
    box = job["box"]
    if not box["done"]:
        st.caption("Processing...")
        return
    st.session_state.job_result = box.get("result")
    st.session_state.job_error = box.get("error")
    st.session_state.processing = False
    st.session_state.job = None
    _cleanup(st.session_state.get("job_paths", []))
    st.session_state.job_paths = []
    st.rerun()


def main() -> None:
    st.set_page_config(page_title="8x8 Class Quality Assessment", layout="wide")
    st.title("8x8 Class Quality Assessment")
    _init_state()
    st.warning("Upload multiple files only if they are parts of the SAME class/session, in chronological order (Part 1, Part 2, ...). Do not merge different classes. Incorrect order can produce wrong timestamps and assessment.")
    videos = st.file_uploader("Video/audio upload(s)", type=["mp4", "mov", "mkv", "webm", "avi", "m4v", "mp3", "wav", "m4a", "aac", "ogg", "flac"], accept_multiple_files=True)
    text_files = st.file_uploader("Text file(s) (.txt/.vtt/.srt)", type=["txt", "vtt", "srt"], accept_multiple_files=True)
    links = st.text_area("Video/transcript link(s), one per line (direct, YouTube, Google Drive)", height=80)
    pasted = st.text_area("Pasted transcript text", height=160)
    if videos:
        st.caption("Selected video/audio order: " + ", ".join(f.name for f in videos))
    if text_files:
        st.caption("Selected text file order: " + ", ".join(f.name for f in text_files))
    allow_frames = st.checkbox("Send video to AI model", value=False)

    if st.session_state.processing:
        c1, c2 = st.columns([1, 1])
        c1.button("Assess quality", type="primary", disabled=True)
        if c2.button("Stop"):
            _reset_job(clean_files=True)
            st.rerun()
        _poll_job()
    else:
        if st.button("Assess quality", type="primary"):
            _reset_job(clean_files=False)
            _start_job(videos, text_files, links, pasted, allow_frames)
            st.rerun()

    err = st.session_state.get("job_error")
    res = st.session_state.get("job_result")
    if err:
        _show_error(err)
    elif res:
        _render(res)


if __name__ == "__main__":
    main()
