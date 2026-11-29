CRITERIA = [
    "Teaching clarity: clear goal/explanation, checks understanding, responds to confusion, effective use of examples/practice.",
    "Engagement & rapport: warm intro, names/personal check-in, individual attention, encourages participation, handles new joiners.",
    "Pacing & structure: managed start, smooth transitions, active middle, recap/HW/clear closing; no long dead air or abrupt end.",
    "Communication/setup cues: from transcript detect repeated 'can't hear/can you hear/repeat', garbled text, long gaps; from visuals/audio when observable note setup/clarity.",
    "Learning value: purpose, progression, practice/application, feedback/correction, recap/homework/follow-up.",
]

LABELS = {
    "Excellent": "Strong observable evidence across rapport, individual attention, clear teaching, structure, and learning value; minimal friction.",
    "Good": "Solid class with clear teaching/interaction; most criteria met; minor gaps only (small friction, missing HW/recap, slight energy dip).",
    "Average": "Functional but repeated noticeable gaps: limited rapport, weak structure/closure, repeated communication friction, uneven engagement, missing follow-up.",
    "Poor": "Major/severe gaps harming learning: chaotic/disorganized start, no rapport/intro, jumped into content, unprofessional language, pervasive communication breakdown, very low interaction/learning.",
}


def _calibration() -> str:
    return """Calibration (evidence-based, transcript-aware):
- Choose the lowest label fully supported by observable evidence. Do not default to Good.
- Excellent is possible from transcript-only when speech clearly shows warm rapport, individual attention, clear teaching, structure, and learning value; note unobservable modalities.
- Do NOT penalize unobservable modalities. Never infer tone/camera/background/audio quality from transcript alone.
- Communication friction: isolated check = neutral/minor; repeated can't-hear/repeat/garbled/long gaps = noticeable; pervasive breakdown blocking learning = severe.
- Professionalism/management: disorganized start, topic confusion, unprofessional/frustrated language, chaotic waiting are major negative signals.
- Do not infer quality from praise words or activity type alone; evaluate structure, inclusion, clarity, and completion.
- Good requires most criteria clearly met with no major gap. Weak/known quality issue sessions are NEVER Good or Excellent."""


def rubric_text() -> str:
    criteria = "\n".join(f"- {c}" for c in CRITERIA)
    labels = "\n".join(f"- {k}: {v}" for k, v in LABELS.items())
    return f"Criteria:\n{criteria}\n\nLabels:\n{labels}\n\n{_calibration()}"
