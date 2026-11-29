# 8x8 Class Quality Assessment

Local-first Streamlit app that assesses 8x8 online class recording quality using rubric-based, free-tier AI providers.

## What it does

- Accepts: video/audio upload(s), direct/YouTube/Google Drive link(s), pasted transcript, `.txt/.vtt/.srt` upload(s), transcript URL.
- Supports multi-part classes: upload parts in chronological order; they are merged into one assessment with offset timestamps.
- Privacy toggle: “Send sampled video frames to AI provider…” can be turned off to keep frames local and run transcript-only video analysis.
- Handles English, Hindi, Malayalam, and mixed-language inputs where possible.
- Text: analyzed directly with the rubric evaluator.
- Audio: diarized transcript (speaker labels + timestamps) when provider supports it, then transcript-only analysis.
- Video: YouTube captions/transcript first; downloads media only if unavailable. Extracts audio + diarized transcript + timestamped frames (default every 10s, max 30 uniformly sampled across full duration), then multimodal analysis. Falls back to transcript-only with a clear warning on failure.
- Returns exactly one label: `Poor`, `Average`, `Good`, or `Excellent`, with reasons, notable timestamps/moments, and actionable improvements.
- Marks unobservable modalities explicitly and does not hallucinate evidence.

## Requirements

- Python 3.10+
- `ffmpeg` and `ffprobe` on PATH
- At least one configured provider key: `GEMINI_API_KEY`, `GROQ_API_KEY`, and/or `OPENROUTER_API_KEY`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env with provider keys and optional settings
```

## Run

```bash
streamlit run app/main.py
```

## Deploy to Streamlit Community Cloud

1. Push this repo to GitHub. Do not commit `.env`, datasets, or secrets.
2. In [Streamlit Community Cloud](https://share.streamlit.io), create an app with main file `app/main.py`.
3. Ensure `packages.txt` is present (installs `ffmpeg`).
4. In app **Settings → Secrets**, add keys in TOML format:

```toml
GEMINI_API_KEY = "your-gemini-key"
GROQ_API_KEY = "your-groq-key"
ANALYZE_PROVIDER = "auto"
TRANSCRIBE_PROVIDER = "auto"
```

`app/main.py` bridges `st.secrets` into environment variables at startup, so existing `os.getenv` config works on Streamlit Cloud. Reboot the app after changing secrets.

## Environment variables

| Env var | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | - | Gemini transcription/analysis. |
| `GROQ_API_KEY` | - | Groq transcription/text analysis fallback. |
| `OPENROUTER_API_KEY` | - | OpenRouter transcription/text analysis fallback (OpenAI-compatible). |
| `ANALYZE_PROVIDER` | `auto` | `auto`, `gemini`, `groq`, or `openrouter`. |
| `TRANSCRIBE_PROVIDER` | `auto` | `auto`, `gemini`, `groq`, or `openrouter`. |
| `GEMINI_ANALYZE_MODEL` | `gemini-3.5-flash` | Gemini multimodal/text analysis model. |
| `GEMINI_TRANSCRIBE_MODEL` | `gemini-3.5-transcribe` | Gemini diarized transcription model. |
| `GEMINI_ANALYZE_FALLBACK_MODELS` | `gemini-2.5-flash,gemini-2.0-flash` | Comma-separated Gemini analyze fallbacks on retryable/model errors. |
| `GEMINI_TRANSCRIBE_FALLBACK_MODELS` | `gemini-2.5-flash` | Comma-separated Gemini transcription fallbacks. |
| `GROQ_TRANSCRIBE_MODEL` | `whisper-large-v3-turbo` | Groq Whisper transcription model. |
| `GROQ_TRANSCRIBE_FALLBACK_MODELS` | `whisper-large-v3` | Comma-separated Groq transcription fallbacks. |
| `GROQ_ANALYZE_MODEL` | `llama-3.3-70b-versatile` | Groq text analysis model. |
| `GROQ_ANALYZE_FALLBACK_MODELS` | `llama-3.1-8b-instant` | Comma-separated Groq analyze fallbacks. |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter OpenAI-compatible base URL. |
| `OPENROUTER_SITE_URL` | - | Optional OpenRouter `HTTP-Referer` attribution header. |
| `OPENROUTER_APP_NAME` | `8x8 Class Quality Assessment` | Optional OpenRouter `X-Title` attribution header. |
| `OPENROUTER_ANALYZE_MODEL` | `meta-llama/llama-3.3-70b-instruct:free` | OpenRouter text analysis model. |
| `OPENROUTER_ANALYZE_FALLBACK_MODELS` | `google/gemma-3-27b-it:free` | Comma-separated OpenRouter analyze fallbacks. |
| `OPENROUTER_TRANSCRIBE_MODEL` | `openai/gpt-4o-mini-transcribe` | OpenRouter transcription model (unverified; model/endpoint dependent). |
| `OPENROUTER_TRANSCRIBE_FALLBACK_MODELS` | - | Comma-separated OpenRouter transcription fallbacks (unverified). |
| `FRAME_EVERY_S` | `10` | Video frame sampling interval seconds. |
| `MAX_FRAMES` | `30` | Max frames; uniform sampling when exceeded. |
| `MAX_UPLOAD_MB` | `500` | Upload size limit. |
| `MAX_TEXT_BYTES` | `200000` | Text input limit. |
| `TEMP_ROOT` | `/tmp/opencode` | Temp workspace root. |
| `LOG_LEVEL` | `INFO` | Logging verbosity. |

## Privacy and safety

- Recordings/transcripts/media are processed transiently; temp files are deleted in cleanup/finally paths.
- No recordings, transcripts, extracted media, or secrets should be committed.
- Logs avoid secrets and raw media/transcript content; provider/fallback decisions are logged.
- External AI providers are used only when configured/permitted. Confirm organizer-permitted services before processing real child-identifiable recordings.

## Notes / limits

- Provider order is always `gemini > groq > openrouter` in all cases. In `auto`, providers with configured keys are tried in that order; explicit `ANALYZE_PROVIDER`/`TRANSCRIBE_PROVIDER` selects one provider.
- Gemini, Groq, and OpenRouter support configurable model fallback lists; on retryable/model errors the app tries fallback models before moving to the next provider.
- Multimodal video analysis (transcript + frames) requires a multimodal-capable provider (currently Gemini). If multimodal analysis fails, the app drops frames and retries transcript-only analysis in the normal provider order.
- OpenRouter transcription is configurable but **unverified** across models/endpoints. If the selected OpenRouter transcription model is unsupported, the router logs the failure and falls back to the next provider. Diarization/timestamps may be unavailable in OpenRouter/Groq fallbacks; output includes an explicit warning.
- Groq Whisper fallback may not provide speaker diarization; output warns "speaker labels unavailable in fallback".
- Free-tier APIs may return 429/500/503/504/model errors; the app retries/falls back where possible.
- Video frames are sampled evidence; brief visual events can be missed.
- YouTube/Google Drive downloads can fail depending on access/network.
- No training/fine-tuning; assessment is rubric-based.
