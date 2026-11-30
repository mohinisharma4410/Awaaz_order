"""Speech in and out.

Speech-to-text: Wispr Flow REST API (set WISPR_API_KEY). Audio must be 16 kHz mono WAV,
which the browser prepares before upload. Docs: https://api-docs.wisprflow.ai/rest_api
Text-to-speech: gTTS (Google Translate voices), cached on disk.
"""
import base64
import hashlib
import os

import httpx

import lang as L

WISPR_URL = os.environ.get("WISPR_API_URL", "https://platform-api.wisprflow.ai/api/v1/dash/api")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
TTS_DIR = os.path.join(DATA_DIR, "tts")


def wispr_available():
    return bool(os.environ.get("WISPR_API_KEY"))


def wispr_transcribe(wav_bytes, lang_code, dictionary=None):
    """Send audio to Wispr Flow. Returns (text, detected_language)."""
    languages = L.lang_info(lang_code)[2]
    context = {"app": {"name": "Awaaz Order", "type": "other"},
               "dictionary_context": (dictionary or [])[:200]}
    body = {"audio": base64.b64encode(wav_bytes).decode(), "context": context,
            # legacy field; ignored by Wispr when "context" is present, but some versions require it
            "properties": {"app_type": "other", "dictionary": (dictionary or [])[:200],
                           "language": (languages or ["hi"])[0]}}
    if languages:
        body["language"] = languages
    r = httpx.post(WISPR_URL, json=body, timeout=60,
                   headers={"Authorization": f"Bearer {os.environ['WISPR_API_KEY']}"})
    if r.status_code != 200:
        raise RuntimeError(f"Wispr Flow error {r.status_code}: {r.text[:200]}")
    data = r.json()
    return (data.get("text") or "").strip(), data.get("detected_language")


def tts_mp3(text, lang_code):
    """Return path to an mp3 of text spoken in lang_code, or None if no gTTS voice exists."""
    from gtts import gTTS

    voice = L.lang_info(lang_code)[4]
    if not voice or not text.strip():
        return None
    os.makedirs(TTS_DIR, exist_ok=True)
    key = hashlib.sha1(f"{voice}|{text}".encode()).hexdigest()[:20]
    path = os.path.join(TTS_DIR, f"{key}.mp3")
    if not os.path.exists(path):
        tld = "co.in" if voice == "en" else "com"
        gTTS(text=text, lang=voice, tld=tld).save(path)
    return path
