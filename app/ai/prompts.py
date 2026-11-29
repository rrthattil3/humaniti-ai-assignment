import json
from app.ai.rubric import rubric_text

SCHEMA = {
    "quality_label": "Poor|Average|Good|Excellent",
    "reasons": ["specific observation grounded in evidence; cover all criteria and label justification"],
    "notable_moments": [{"time": "HH:MM:SS or section", "observation": "..."}],
    "possible_improvements": ["actionable suggestion tied to observed gap"],
}


def _evidence_type(evidence: dict) -> str:
    if evidence.get("frames"):
        return "transcript_plus_sampled_frames (sampled visual evidence, not continuous video/audio waveform)"
    return "transcript_only (no audio waveform/tone, no visual frames)"


def rules_text(evidence: dict) -> str:
    return f"""Evidence type: {_evidence_type(evidence)}
Rules:
- quality_label must be exactly one of Poor/Average/Good/Excellent.
- Cover all 5 criteria in reasons: teaching clarity, engagement/rapport, pacing/structure, communication/setup cues, learning value. Include why chosen and why not higher.
- Assess session structure: intro/rapport/onboarding, middle teaching/activity, closing/recap/HW/next steps. Missing parts are observable gaps.
- Evaluate communication friction by frequency/impact: isolated check is minor; repeated can't-hear/repeat/garbled/long gaps are noticeable/severe.
- Flag professionalism/management issues: disorganized start, topic confusion, unprofessional/frustrated language, chaotic waiting.
- Do not infer quality from praise words or activity type alone. Use concrete evidence.
- Transcript-only CAN be Excellent when speech clearly supports it; include reason stating audio/video/setup not observable. Never infer unobservable modalities.
- Do not default to Good. Weak/known quality issue sessions are NEVER Good or Excellent.
- notable_moments: HH:MM:SS - observation when timestamps exist; otherwise section/excerpt.
- possible_improvements: actionable and tied to observed gaps. Return ONLY valid JSON."""


def evidence_text(evidence: dict) -> str:
    meta = json.dumps(evidence.get("metadata", {}), ensure_ascii=False)
    warns = evidence.get("warnings", [])
    warn = "\nWarnings:\n- " + "\n- ".join(warns) if warns else ""
    transcript = (evidence.get("transcript") or "")[:12000]
    block = f"\nTranscript/text evidence:\n{transcript}" if transcript else "\nTranscript/text evidence: none"
    frames = evidence.get("frame_times", [])
    fline = f"\nSampled frame timestamps: {', '.join(frames)}" if frames else ""
    return f"Metadata: {meta}{warn}{fline}{block}"


def build_prompt(evidence: dict) -> str:
    parts = [
        "You are a strict but fair rubric-based evaluator for 8x8 online class recordings.",
        "Assess quality using only provided evidence. No training/fine-tuning.",
        "Use observable evidence only. Do not hallucinate missing modalities.",
        "", rubric_text(), "", "Return ONLY valid JSON with this schema:",
        json.dumps(SCHEMA, ensure_ascii=False), "", rules_text(evidence), "", evidence_text(evidence),
    ]
    return "\n".join(parts)
