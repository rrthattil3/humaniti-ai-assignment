CRITERIA = [
    "Teaching clarity: goal/structure, clear explanation, checks for understanding, handles confusion.",
    "Engagement & rapport: warm intro, names/rapport, individual attention, pleasant/energetic interaction, new-joiner onboarding.",
    "Pacing & delivery: steady flow, clear intro/conclusion, no long dead air, transitions, time management.",
    "Audio/video/setup: audible audio, camera/face visible, 8x8 background, lighting, screen/content when observable. From transcript, infer audio issues only from explicit cues: repeated 'can't hear/can you hear', garbled/misplaced words, unnatural phrasing, long unexplained gaps.",
    "Learning value: purpose, progression, practice/application, recap, homework/follow-up when apt.",
]

LABELS = {
    "Excellent": "Strong observable evidence: warm rapport, individual attention, clear teaching, active engagement, solid learning value/structure; minimal gaps.",
    "Good": "Solid class; most observable criteria met with clear evidence; minor gaps only (e.g. slightly low energy, missing HW/recap, small clarity issue).",
    "Average": "Functional but repeated noticeable gaps affecting learning: weak energy/rapport, clarity issues, weak onboarding, pacing gaps, missing HW/follow-up, or noticeable audio-issue cues in transcript.",
    "Poor": "Severe/known quality issues or major gaps harming learning: no real rapport/intro, chaotic start, unprofessional language, very low interaction/learning, or severe observed/setup/audio issues.",
}


def _calibration() -> str:
    return """Calibration (fair, evidence-based):
- Choose the label best supported by observable evidence. Do not default to Good.
- Excellent is possible from transcript-only evidence when speech clearly shows strong rapport, individual attention, clear teaching, engagement, and learning value; explicitly note unobservable modalities.
- Do NOT penalize unobservable modalities. Mark them "not observable from available evidence".
- Transcript-observable audio/quality cues: frequent "can you hear me?/I can't hear you/audio issue", garbled or misplaced words, unnatural/broken phrasing, long pauses/gaps between timestamps, repeated requests to repeat. Treat repeated cues as noticeable/severe gaps.
- Transcript-observable Poor signals: no warm intro/rapport, jumped straight into lesson/revision, disorganized/chaotic start, unprofessional/frustrated language, no meaningful interaction, no conclusion/recap, very low learning value, severe audio-issue cues.
- Transcript-observable Average signals: limited rapport/energy, weak onboarding, repeated clarity/pacing issues, missing HW/recap/follow-up, interaction present but uneven, noticeable audio-issue cues.
- Good requires clear evidence most criteria met and no major gap harming learning.
- Weak/known quality issue sessions are NEVER Good or Excellent. Severe observed setup/audio issues => Poor."""


def rubric_text() -> str:
    criteria = "\n".join(f"- {c}" for c in CRITERIA)
    labels = "\n".join(f"- {k}: {v}" for k, v in LABELS.items())
    return f"Criteria:\n{criteria}\n\nLabels:\n{labels}\n\n{_calibration()}"
