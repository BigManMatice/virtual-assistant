"""Voice chat with NOVA — cross-platform (Windows now, Linux later).

STT: faster-whisper  (local, offline, CPU-friendly)
TTS: Piper TTS       (local, offline, neural English + Dutch voices)
Audio: sounddevice   (cross-platform mic / speakers)

Run:
    python scripts/chat_voice.py

You speak into the mic, NOVA speaks back.
Commands: /lang en|nl | /voice on|off | /quit
"""

from __future__ import annotations

import platform
import tempfile
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf

from nova.llm.adapter import default_adapter

# ---------------------------------------------------------------------------
# Optional heavy deps (STT / TTS) — identical on Windows and Linux
# ---------------------------------------------------------------------------

try:
    from faster_whisper import WhisperModel

    _STT_AVAILABLE = True
except ImportError:  # pragma: no cover
    _STT_AVAILABLE = False

try:
    import piper_tts as piper

    _TTS_AVAILABLE = True
except ImportError:  # pragma: no cover
    try:
        import piper  # type: ignore[no-redef]  # older package name

        _TTS_AVAILABLE = True
    except ImportError:
        _TTS_AVAILABLE = False


# ---------------------------------------------------------------------------
# System prompts
# ---------------------------------------------------------------------------

SYSTEM_EN = (
    "You are NOVA. You ALWAYS reply in English only. "
    "Even if the user writes in Dutch, you must reply in English. "
    "Never reply in Dutch unless the user explicitly says 'reply in Dutch'. "
    "You are helpful, concise, and privacy-focused. You run on the user's own hardware."
)

SYSTEM_NL = (
    "Je bent NOVA. Je antwoordt in het Nederlands omdat de gebruiker "
    "expliciet om het Nederlands heeft gevraagd. "
    "Je bent behulpzaam, bondig en privacygericht. "
    "Je draait op de eigen hardware van de gebruiker."
)


# ---------------------------------------------------------------------------
# STT — Speech-to-Text (faster-whisper)
# ---------------------------------------------------------------------------

class SpeechToText:
    """Record audio from the microphone and transcribe with faster-whisper."""

    def __init__(self, model_size: str = "small", device: str = "cpu") -> None:
        self.enabled = _STT_AVAILABLE
        self._model = None
        if self.enabled:
            try:
                self._model = WhisperModel(model_size, device=device, compute_type="int8")
            except Exception:  # noqa: BLE001
                self.enabled = False
                self._model = None
        self.sample_rate = 16000
        self.channels = 1

    def record(self, seconds: float = 5.0) -> str:
        """Record `seconds` of audio and return transcribed text."""
        if not self.enabled or self._model is None:
            return ""

        print(f"🎙️  Listening ({seconds:.0f}s)... ", end="", flush=True)
        audio = sd.rec(
            int(seconds * self.sample_rate),
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype="float32",
        )
        sd.wait()
        print("done.")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            sf.write(tmp_path, audio, self.sample_rate)
            segments, _ = self._model.transcribe(tmp_path, beam_size=5)
            text = " ".join(seg.text for seg in segments).strip()
        finally:
            Path(tmp_path).unlink(missing_ok=True)

        return text


# ---------------------------------------------------------------------------
# TTS — Text-to-Speech (Piper)
# ---------------------------------------------------------------------------

class TextToSpeech:
    """Synthesize text to speech using Piper (offline neural voices)."""

    def __init__(
        self,
        model_path: str | None = None,
        config_path: str | None = None,
    ) -> None:
        self.enabled = _TTS_AVAILABLE
        self._piper = None
        self.sample_rate = 22050

        if self.enabled and model_path and config_path:
            try:
                self._piper = piper.PiperVoice.load(model_path, config_path)
                self.sample_rate = self._piper.config.sample_rate
            except Exception:  # noqa: BLE001
                self.enabled = False
                self._piper = None
        elif self.enabled:
            self.enabled = False

    def say(self, text: str) -> None:
        """Speak text aloud through the default audio device."""
        if not self.enabled or self._piper is None:
            return

        clean = text.replace("**", "").replace("*", "").replace("`", "")
        audio = np.fromiter(self._piper.synthesize(clean), dtype=np.float32)
        sd.play(audio, self.sample_rate)
        sd.wait()


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    stt = SpeechToText()
    tts = TextToSpeech()

    mode = "en"
    print("NOVA voice chat (cross-platform: Windows now, Linux later)")
    print("Commands: /lang en|nl | /voice on|off | /quit")
    print(f"OS: {platform.system()} {platform.release()}")
    print(f"STT: {'on' if stt.enabled else 'off — pip install faster-whisper'}")
    print(f"TTS: {'on' if tts.enabled else 'off — pip install piper-tts + voice model'}")
    print("Speak into your microphone when prompted.")
    print()

    while True:
        try:
            user = stt.record(seconds=5.0).strip()
            if not user:
                try:
                    user = input("You (type): ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\nGoodbye! / Tot ziens!")
                    break
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! / Tot ziens!")
            break

        if not user:
            continue
        if user in {"/quit", "/exit", "/q"}:
            print("Goodbye! / Tot ziens!")
            break
        if user == "/lang en":
            mode = "en"
            print("(replies in English)")
            continue
        if user == "/lang nl":
            mode = "nl"
            print("(antwoorden in het Nederlands)")
            continue
        if user == "/voice on":
            print("(voice is always on when TTS is configured)")
            continue
        if user == "/voice off":
            print("(voice disabled — text only)")
            continue
        if user.startswith("/lang") or user.startswith("/voice"):
            print("Unknown command. Use: /lang en, /lang nl, /voice on, /voice off")
            continue

        system = SYSTEM_EN if mode == "en" else SYSTEM_NL
        result = default_adapter.generate(user, system=system, temperature=0.7)
        tag = f"({result.provider}, {result.model})"
        print(f"\nNOVA {tag}: {result.text}\n")
        tts.say(result.text)


if __name__ == "__main__":
    main()
