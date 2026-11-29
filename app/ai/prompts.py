import json
from app.ai.rubric import rubric_text

SCHEMA = {
    "quality_label": "Poor|Average|Good|Excellent",
    "reasons": ["specific observation grounded in evidence; cover criteria and label justification"],
    "notable_moments": [{"time": "HH:MM:SS or section", "observation": "..."}],
    "possible_improvements": ["actionable suggestion tied to observed gap"],
}


def _evidence_type(evidence: dict) -> str:
    if evidence.get("frames"):
        return "transcript_plus_sampled_frames (frames are sampled evidence, not continuous video)"
    return "transcript_only (no audio waveform/tone, no visual frames)"


def rules_text(evidence: dict) -> str:
    etype = _evidence_type(evidence)
    return f"""Evidence type: {etype}
Rules:
- quality_label must be exactly one of Poor/Average/Good/Excellent.
- Evaluate observable criteria: clarity, engagement/rapport, pacing/delivery, setup/audio/video (if observable), learning value.
- Transcript-only evidence CAN be Excellent/Good/Average/Poor based on speech evidence. If transcript-only, include a reason stating audio/video/setup are not observable from available evidence.
- Do NOT penalize unobservable modalities. Never infer tone, face visibility, background, camera state, or audio quality from transcript alone.
- DO detect audio/communication issues from transcript cues: repeated "can you hear me?/I can't hear you", requests to repeat, garbled/misplaced words, unnatural broken phrasing, long unexplained gaps between timestamps. Cite these as evidence when present.
- Be fair and evidence-based: not generous, not punitive. Absence of evidence is not evidence of quality or poor quality.
- Do not default to Good. Weak/known quality issue sessions are NEVER Good or Excellent.
- Major transcript-observable gaps (no intro/rapport, jumped straight into content, disorganized/chaotic start, unprofessional language, very low interaction, no recap/conclusion) must pull label down.
- In reasons, cite concrete evidence for strengths AND weaknesses; include why chosen and why not higher.
- notable_moments: HH:MM:SS - observation when timestamps exist; otherwise section/excerpt.
- possible_improvements: actionable and tied to observed gaps.
- Return ONLY valid JSON matching the schema."""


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
