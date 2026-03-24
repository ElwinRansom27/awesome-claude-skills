"""Voice interface for Sol - speech-to-text and text-to-speech."""

import subprocess
import sys
import tempfile
from pathlib import Path

from sol.agents.mirror import MirrorSoul


def _stt_whisper(model_name: str = "base") -> str:
    """Record audio and transcribe with Whisper."""
    try:
        import whisper
    except ImportError:
        raise ImportError("Voice input requires openai-whisper. Install with: pip install 'sol[voice]'")

    # Record audio using system mic (requires sox/arecord)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        temp_path = f.name

    print("Listening... (press Ctrl+C to stop recording)")
    try:
        if sys.platform == "darwin":
            # macOS: use sox
            subprocess.run(
                ["rec", "-q", temp_path, "rate", "16000", "channels", "1"],
                check=True,
            )
        else:
            # Linux: use arecord
            subprocess.run(
                ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", temp_path],
                check=True,
            )
    except KeyboardInterrupt:
        pass

    model = whisper.load_model(model_name)
    result = model.transcribe(temp_path)
    Path(temp_path).unlink(missing_ok=True)
    return result["text"].strip()


def _tts_speak(text: str, voice: str = "en_US-lessac-medium") -> None:
    """Speak text aloud."""
    if sys.platform == "darwin":
        # macOS: use built-in say command
        subprocess.run(["say", text])
    else:
        # Try piper TTS first, fall back to espeak
        try:
            subprocess.run(
                ["piper", "--model", voice, "--output-raw"],
                input=text.encode(),
                stdout=subprocess.PIPE,
            )
        except FileNotFoundError:
            try:
                subprocess.run(["espeak", text])
            except FileNotFoundError:
                print(f"[No TTS available] Sol: {text}")


def voice_loop(mirror: MirrorSoul, config: dict) -> None:
    """Run a voice conversation loop."""
    voice_cfg = config["interfaces"]["voice"]
    stt_model = voice_cfg.get("stt_model", "base")
    tts_voice = voice_cfg.get("tts_voice", "en_US-lessac-medium")

    print("Sol Voice Mode — speak to your mirror soul")
    print("Press Ctrl+C to stop recording, Ctrl+C twice to quit\n")

    while True:
        try:
            text = _stt_whisper(stt_model)
            if not text:
                continue

            print(f"You: {text}")
            response = mirror.respond(text)
            print(f"Sol: {response}")
            _tts_speak(response, tts_voice)

        except KeyboardInterrupt:
            print("\nGoodbye.")
            break
