"""Voice chat with NOVA — cross-platform (Windows now, Linux later).

STT: faster-whisper  (local, offline, CPU-friendly)
TTS: Piper TTS       (local, offline, neural English + Dutch voices)
Audio: sounddevice   (cross-platform mic / speakers)

Run:
    python scripts/chat_voice.py

You speak into the mic, NOVA speaks back.
If the microphone isn't available, type your input instead.
Commands: /lang en|nl | /quit
"""

from __future__ import annotations

import os
import platform
import threading
import time
from pathlib import Path

# Suppress tqdm's background monitor thread so Ctrl+C exit stays clean
# (no "Exception ignored in atexit callback ... KeyboardInterrupt" noise).
os.environ.setdefault("TQDM_DISABLE", "1")

import numpy as np
import sounddevice as sd

from nova.llm.adapter import default_adapter
from nova.tools.registry import get as get_tool

# ---------------------------------------------------------------------------
# Configuration (override via environment, no code edit needed)
# ---------------------------------------------------------------------------

WHISPER_MODEL = os.environ.get("NOVA_WHISPER_MODEL", "small")
# Whisper model sizes: tiny (fastest, least accurate), base, small (default),
# medium, large (slowest, most accurate). Larger = better STT accuracy.

# Auto-detect Piper voice models next to this script so TTS "just works"
# without editing code. Looks for <name>.onnx + <name>.onnx.json pairs and
# tries to classify language from the filename (en_, nl_, etc.).
_AUTO_VOICES: dict[str, tuple[str, str]] = {}
for _candidate in Path(".").glob("*.onnx"):
    _config = _candidate.with_suffix(".onnx.json")
    if not _config.exists():
        continue
    _name = _candidate.stem  # e.g. en_US-lessac-medium
    _lang = _name.split("_")[0].lower() if "_" in _name else "en"
    _AUTO_VOICES[_lang] = (str(_candidate), str(_config))

_DEFAULT_VOICE_LANG = next(iter(_AUTO_VOICES)) if _AUTO_VOICES else None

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
    "You are helpful, concise, and privacy-focused. You run on the user's own hardware. "
    "For math or reasoning questions, think step by step and give the exact answer."
)

SYSTEM_NL = (
    "Je bent NOVA. Je antwoordt in het Nederlands omdat de gebruiker "
    "expliciet om het Nederlands heeft gevraagd. "
    "Je bent behulpzaam, bondig en privacygericht. "
    "Je draait op de eigen hardware van de gebruiker. "
    "Denk stap-voor-stap bij reken- en redenvragen en geef het exacte antwoord."
)


# ---------------------------------------------------------------------------
# STT — Speech-to-Text (faster-whisper)
# ---------------------------------------------------------------------------

class SpeechToText:
    """Record audio from the microphone and transcribe with faster-whisper.

    Recording runs in a daemon thread with a timeout so it can never block
    forever. Falls back to empty string (caller handles typed input).
    """

    def __init__(self, model_size: str = WHISPER_MODEL, device: str = "cpu") -> None:
        self.enabled = _STT_AVAILABLE
        self._model = None
        self._model_size = model_size
        self._device = device
        self.sample_rate = 16000
        self.channels = 1

    def _ensure_model(self) -> bool:
        """Load the Whisper model on first use (lazy, so startup is instant)."""
        if self._model is not None:
            return True
        if not self.enabled:
            return False
        try:
            print("[Loading STT model (first run, one-time)…]", flush=True)
            self._model = WhisperModel(
                self._model_size, device=self._device, compute_type="int8"
            )
            print("[STT model ready]", flush=True)
            return True
        except Exception:  # noqa: BLE001
            self.enabled = False
            self._model = None
            return False

    def record(self, seconds: float = 5.0) -> str:
        """Record `seconds` of audio and return transcribed text.

        Returns "" if STT is disabled, the mic is unavailable, or recording
        is interrupted/times out.
        """
        if not self._ensure_model():
            return ""

        print(f"[Listening ({seconds:.0f}s)... Ctrl+C to skip to typing]")

        result = {"text": ""}
        error = {"exc": None}

        def _record() -> None:
            try:
                frames_needed = int(seconds * self.sample_rate)
                audio = np.zeros(
                    (frames_needed, self.channels), dtype=np.float32
                )
                frames_read = 0
                with sd.InputStream(
                    samplerate=self.sample_rate,
                    channels=self.channels,
                    dtype="float32",
                ) as stream:
                    while frames_read < frames_needed:
                        remaining = frames_needed - frames_read
                        chunk, _overflowed = stream.read(remaining)
                        if len(chunk) > 0:
                            end = frames_read + len(chunk)
                            audio[frames_read:end] = chunk
                            frames_read = end
                audio_1d = audio[:frames_read].flatten().astype(np.float32)
                if frames_read == 0 or not np.any(audio_1d):
                    result["text"] = ""
                    return
                # language=None lets the multilingual Whisper model auto-detect
                # Dutch vs English (and other languages) on every utterance.
                segments, _ = self._model.transcribe(
                    audio_1d, beam_size=5, language=None
                )
                result["text"] = " ".join(seg.text for seg in segments).strip()
            except KeyboardInterrupt:
                result["text"] = "__keyboard_interrupt__"
            except Exception as exc:  # noqa: BLE001
                error["exc"] = exc

        thread = threading.Thread(target=_record, daemon=True)
        thread.start()
        # Allow plenty of time: recording (seconds) + Whisper CPU transcription
        # (can take several seconds on int8). No rush — user can Ctrl+C to skip.
        thread.join(timeout=max(seconds * 4, 20))

        if thread.is_alive():
            print("\n[Recording timed out — switching to typed input]")
            return ""

        if result["text"] == "__keyboard_interrupt__":
            print("\n[Recording cancelled — switching to typed input]")
            raise KeyboardInterrupt

        if error["exc"]:
            print(f"\n[Microphone error: {error['exc']} — switching to typed input]")
            return ""

        if result["text"]:
            print(f"[Heard: {result['text']}]")
        else:
            print("[Nothing heard — switching to typed input]")

        return result["text"]


# ---------------------------------------------------------------------------
# TTS — Text-to-Speech (Piper)
# ---------------------------------------------------------------------------

class TextToSpeech:
    """Synthesize text to speech using Piper (offline neural voices).

    Loads one voice per detected language code (from filename prefix, e.g.
    en_US-*.onnx → "en", nl_*.onnx → "nl") and switches between them based on
    the language passed to say().
    """

    def __init__(self) -> None:
        self.enabled = _TTS_AVAILABLE
        self._voices: dict[str, object] = {}
        self.sample_rates: dict[str, int] = {}
        self.default_lang = _DEFAULT_VOICE_LANG

        if not self.enabled or not _AUTO_VOICES:
            self.enabled = False
            return

        for lang, (model_path, config_path) in _AUTO_VOICES.items():
            try:
                voice = piper.PiperVoice.load(model_path, config_path)
                self._voices[lang] = voice
                self.sample_rates[lang] = voice.config.sample_rate
                print(f"[TTS voice loaded: {lang} → {Path(model_path).name}]")
            except Exception:  # noqa: BLE001
                continue

        if not self._voices:
            self.enabled = False

    def say(self, text: str, lang: str | None = None) -> None:
        """Speak text aloud using the voice matching `lang` (e.g. "en" or "nl").

        Falls back to the default voice if no voice for `lang` is loaded, and
        falls back to any loaded voice if the default is missing too.
        """
        if not self.enabled:
            return

        lang = lang or self.default_lang or "en"
        voice = self._voices.get(lang)
        if voice is None:
            # try default, then any available voice
            voice = self._voices.get(self.default_lang or "en")
        if voice is None:
            voice = next(iter(self._voices.values()), None)
        if voice is None:
            return

        sample_rate = self.sample_rates.get(
            lang, next(iter(self.sample_rates.values()), 22050)
        )

        clean = text.replace("**", "").replace("*", "").replace("`", "")
        try:
            chunks = list(voice.synthesize(clean))
            if not chunks:
                return
            audio = np.concatenate(
                [c.audio_float_array for c in chunks if c.audio_float_array is not None]
            ).astype(np.float32)
            if audio.size:
                # Tiny delay lets the audio device initialize so the first
                # syllable isn't cut off on Windows.
                time.sleep(0.25)
                sd.play(audio, sample_rate)
                sd.wait()
        except KeyboardInterrupt:
            sd.stop()
        except Exception:  # noqa: BLE001 — TTS failure shouldn't kill chat
            pass


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    stt = SpeechToText()
    tts = TextToSpeech()

    mode = "en"
    print("NOVA voice chat (cross-platform: Windows now, Linux later)")
    print("Commands: /lang en|nl | /quit")
    print(f"OS: {platform.system()} {platform.release()}")
    print(f"STT: {'on' if stt.enabled else 'off — pip install faster-whisper'}")
    print(f"TTS: {'on' if tts.enabled else 'off — pip install piper-tts + voice model'}")
    if tts.enabled:
        langs = ", ".join(sorted(tts._voices.keys()))
        print(f"TTS voices: {langs} (switches with /lang)")
    print("Tip: if the mic hangs, press Ctrl+C to switch to typed input.")
    print()

    while True:
        try:
            try:
                user = stt.record(seconds=5.0).strip()
            except KeyboardInterrupt:
                user = ""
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
        if user.startswith("/lang") or user.startswith("/voice"):
            print("Unknown command. Use: /lang en, /lang nl, /quit")
            continue

        # Try a quick web search so NOVA can answer current-events questions
        # ("what's going on today"). Degrades gracefully with no internet.
        web_ctx = ""
        try:
            search_tool = get_tool("web_search")
            if search_tool is not None:
                sr = search_tool.call({"query": user})
                if sr.ok and sr.output and "No web results found" not in sr.output:
                    web_ctx = (
                        "\n\nCurrent web search results for the user's question:\n"
                        + sr.output
                        + "\nUse these to answer if relevant."
                    )
        except Exception:  # noqa: BLE001 — no internet, continue without it
            web_ctx = ""

        system = SYSTEM_EN if mode == "en" else SYSTEM_NL
        if web_ctx:
            system += web_ctx
        result = default_adapter.generate(user, system=system, temperature=0.3)
        tag = f"({result.provider}, {result.model})"
        print(f"\nNOVA {tag}: {result.text}\n")
        tts.say(result.text, lang=mode)


if __name__ == "__main__":
    main()
