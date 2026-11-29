from app.config import LABELS
from app.utils.log import get_logger
from app.utils.timefmt import ensure_moment_line

logger = get_logger(__name__)
SEVERE = ["camera off", "camera was turned off", "face not visible", "can't see his face",
          "no 8x8 background", "without background", "missing background", "inaudible",
          "poor audio", "audio is poor", "known quality issue", "repeated quality issues",
          "unprofessional language", "chaotic start", "pervasive communication breakdown"]
VERY_SEVERE = ["face not visible", "can't see his face", "no 8x8 background", "without background",
               "known quality issue", "repeated quality issues", "inaudible", "chaotic start"]
WEAK = ["jumped straight into", "without proper rapport", "no proper intro", "no warm intro",
        "disorganized start", "abrupt ending", "no clear closing", "no recap", "no homework",
        "no time for new joiners", "no self-introduction", "repeated can you hear",
        "repeated can't hear", "repeated requests to repeat", "very low interaction"]


def clean_label(value: str) -> str:
    v = str(value or "").strip().lower()
    for label in LABELS:
        if v == label.lower():
            return label
    for label in LABELS:
        if label.lower() in v:
            return label
    return "Average"


def _clean_list(value) -> list[str]:
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    if value:
        return [str(value).strip()]
    return []


def _moments(value) -> list[str]:
    items = value if isinstance(value, list) else _clean_list(value)
    out = [ensure_moment_line(x) for x in items if str(x).strip()]
    return out or ["No specific timestamp/moment identified."]


def _cap_label(label: str, text: str) -> str:
    if label not in {"Good", "Excellent"}:
        return label
    low = text.lower()
    severe = sum(1 for s in SEVERE if s in low)
    very = sum(1 for s in VERY_SEVERE if s in low)
    weak = sum(1 for s in WEAK if s in low)
    if very >= 1 or severe >= 2 or (severe >= 1 and weak >= 1):
        logger.warning("label capped from=%s to=Poor", label)
        return "Poor"
    if severe >= 1 or weak >= 2:
        logger.warning("label capped from=%s to=Average", label)
        return "Average"
    return label


def format_result(raw: dict) -> dict:
    reasons = _clean_list(raw.get("reasons"))
    improvements = _clean_list(raw.get("possible_improvements", raw.get("improvements")))
    moments = _moments(raw.get("notable_moments", raw.get("moments", [])))
    label = clean_label(raw.get("quality_label", raw.get("label")))
    blob = " ".join(reasons + moments + improvements)
    return {
        "quality_label": _cap_label(label, blob),
        "reasons": reasons or ["Assessment based on available evidence."],
        "notable_moments": moments,
        "possible_improvements": improvements or ["Provide clearer evidence for a more detailed assessment."],
    }
