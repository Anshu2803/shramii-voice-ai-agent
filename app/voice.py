"""Voice layer: ElevenLabs text-to-speech + speech-to-text.

The LangGraph brain is unchanged; this module only turns agent text into
speech and customer speech into text.

Setup:
    ELEVENLABS_API_KEY=...        (required for real voice)
    ELEVENLABS_VOICE_ID=...       (optional; defaults to a stock voice)
    pip install elevenlabs

Without a key, speak() prints the line and transcribe() raises, so the
text simulation in run_demo.py keeps working offline.
"""
import os


def speak(text: str, out_path: str = "output/agent_voice.mp3") -> str:
    """Synthesize agent speech with ElevenLabs; returns the audio file path."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print(f"[voice disabled - set ELEVENLABS_API_KEY] Agent: {text}")
        return ""
    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(api_key=api_key)
    voice_id = os.getenv("ELEVENLABS_VOICE_ID")
    if not voice_id:
        # Free plans cannot use library voices via API; use a voice from the
        # account itself (premade/generated), which the free tier allows.
        voices = client.voices.get_all().voices
        usable = [v for v in voices if getattr(v, "category", "") != "library"] or voices
        voice_id = usable[0].voice_id
        print(f"[voice] Using voice: {usable[0].name} ({voice_id})")
    audio = client.text_to_speech.convert(
        voice_id=voice_id,
        model_id="eleven_multilingual_v2",  # Hindi + English
        text=text,
        output_format="mp3_44100_128",
    )
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        for chunk in audio:
            f.write(chunk)
    print(f"[voice] Agent audio saved to {out_path} - playing it now")
    try:
        os.startfile(os.path.abspath(out_path))  # Windows: open in default player
    except (AttributeError, OSError):
        pass
    return out_path


def transcribe(audio_path: str) -> str:
    """Transcribe a customer recording with ElevenLabs Scribe (Hindi/English)."""
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("Set ELEVENLABS_API_KEY to transcribe customer audio")
    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(api_key=api_key)
    with open(audio_path, "rb") as f:
        result = client.speech_to_text.convert(file=f, model_id="scribe_v1")
    return result.text
