"""Voice chat with NOVA — cross-platform (Windows now, Linux later).

STT: faster-whisper  (local, offline, CPU-friendly)
TTS: Piper TTS       (local, offline, neural English + Dutch voices)
Audio: sounddevice   (cross-platform mic / speakers)

Run:
    python scripts/chat_voice.py

You speak into the mic, NOVA speaks back.
Speak while NOVA is talking to interrupt her (barge-in).
If the microphone isn't available, type your input instead.
Commands: /lang en|nl | /quit
"""

from __future__ import annotations

import json
import os
import platform
import re
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

# Suppress tqdm's background monitor thread so Ctrl+C exit stays clean
# (no "Exception ignored in atexit callback ... KeyboardInterrupt" noise).
os.environ["TQDM_DISABLE"] = "1"

import numpy as np
import sounddevice as sd

from nova.agent.service import SupervisorTeam
from nova.llm.adapter import default_adapter
from nova.tools.registry import get as get_tool

# ---------------------------------------------------------------------------
# Configuration (override via environment, no code edit needed)
# ---------------------------------------------------------------------------

WHISPER_MODEL = os.environ.get("NOVA_WHISPER_MODEL", "small")
MIC_DEVICE = os.environ.get("NOVA_MIC_DEVICE")
# Whisper model sizes: tiny (fastest, least accurate), base, small (default),
# medium (better accuracy for mixed EN/NL), large (slowest, most accurate).

# VAD / Barge-in tuning (adjust for your mic/room; headphones work best)
VAD_SILENCE_RMS = float(os.environ.get("NOVA_VAD_SILENCE_RMS", "0.015"))
BARGE_IN_RMS = float(os.environ.get("NOVA_BARGE_IN_RMS", "0.035"))
SILENCE_DURATION = float(os.environ.get("NOVA_SILENCE_DURATION", "1.1"))

# Auto-detect Piper voice models next to this script so TTS "just works"
# without editing code. Looks for <name>.onnx + <name>.onnx.json pairs and
# tries to classify language from the filename (en_, nl_, etc.).
_AUTO_VOICES: dict[str, tuple[str, str]] = {}
PROJECT_ROOT = Path(__file__).resolve().parent.parent
for _candidate in PROJECT_ROOT.glob("*.onnx"):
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
    "You are NOVA, a smart, natural voice assistant running on the user's hardware. "
    "ALWAYS reply in English only (unless the user explicitly asks to reply in Dutch). "
    "Keep answers concise, conversational, and spoken-friendly (1-3 sentences unless asked for detail). "
    "When background facts from web search are provided, synthesize the actual facts and answer directly. "
    "NEVER output URLs, links, domain names, source citations, or tell the user to visit a website. "
    "If the user's message seems garbled or incomplete, ask a short clarifying question instead of guessing. "
    "For math or reasoning questions, think step by step and give the exact answer."
)

SYSTEM_NL = (
    "Je bent NOVA, een slimme, natuurlijke spraakassistent die op de eigen hardware van de gebruiker draait. "
    "Antwoord altijd in het Nederlands, bondig en in natuurlijke spreektaal (1-3 zinnen tenzij om detail wordt gevraagd). "
    "Als er achtergrondfeiten uit een zoekopdracht worden meegegeven, vat dan direct de feiten samen als één duidelijk antwoord. "
    "Geef NOOIT URL's, links, websitenamen of bronvermeldingen, en verwijs de gebruiker nooit naar een website. "
    "Als de vraag onduidelijk of afgebroken klinkt, vraag dan kort om verduidelijking. "
    "Denk stap-voor-stap bij reken- en redenvragen en geef het exacte antwoord."
)


@dataclass(frozen=True)
class TranscriptResult:
    text: str
    language: str = "en"
    language_probability: float = 0.0


def normalize_language(language: str | None) -> str:
    if language and language.lower().startswith("nl"):
        return "nl"
    return "en"


def detect_typed_language(text: str) -> str:
    """Best-effort language detection for typed fallback input."""
    lowered = text.lower().replace("’", "'")

    if re.search(r"\bwhat'?s\b.*\bgoing\b.*\bon\b", lowered):
        return "en"
    if re.search(r"\bwhat\b.*\b(is|are)\b.*\bgoing\b.*\bon\b", lowered):
        return "en"
    if re.search(r"\bhow\b.*\b(are|can|do|is)\b.*\b(you|i)\b", lowered):
        return "en"
    if re.search(r"\bwat\b.*\b(is|zijn)\b.*\b(er|gaande|aan)\b", lowered):
        return "nl"
    if re.search(r"\bhoe\b.*\bkan\b.*\b(ik|je|u)\b", lowered):
        return "nl"

    words = re.findall(r"[a-zA-ZÀ-ÿ]+", lowered)
    if not words:
        return "en"

    dutch_markers = {
        "een", "als", "ben", "betekent", "dag", "dat", "de", "dit", "een",
        "geef", "hoe", "het", "heb", "ik", "jij", "kun", "kan", "met",
        "niet", "naar", "nederlands", "ons", "over", "waar", "waarom",
        "wat", "welke", "zijn", "zou", "u", "voor", "van",
        "gaande", "hallo", "goedemorgen", "goedemiddag", "goedenavond",
        "ja", "jo", "hé", "daar", "dit", "kan", "er",
    }
    english_markers = {
        "a", "are", "can", "do", "english", "give", "he", "how", "i",
        "is", "it", "me", "of", "please", "what", "when", "where",
        "why", "with", "you", "your",
        "hello", "hey", "go", "going", "hi",
    }
    dutch_score = sum(word in dutch_markers for word in words)
    english_score = sum(word in english_markers for word in words)
    return "nl" if dutch_score > english_score else "en"


# ---------------------------------------------------------------------------
# STT — Speech-to-Text (faster-whisper + energy VAD)
# ---------------------------------------------------------------------------

class SpeechToText:
    """Record audio dynamically using energy-based VAD and transcribe with faster-whisper."""

    def __init__(self, model_size: str = WHISPER_MODEL, device: str = "cpu") -> None:
        self.enabled = _STT_AVAILABLE
        self._model = None
        self._model_size = model_size
        self._device = device
        self.sample_rate = 16000
        self.channels = 1
        self.input_device = int(MIC_DEVICE) if MIC_DEVICE and MIC_DEVICE.isdigit() else None

    def _ensure_model(self) -> bool:
        """Load the Whisper model on first use (lazy, so startup is instant)."""
        if self._model is not None:
            return True
        if not self.enabled:
            return False
        try:
            print("[Loading STT model (first run, one-time)…]", flush=True)
            self._model = WhisperModel(
                self._model_size,
                device=self._device,
                compute_type="int8",
            )
            print("[STT model ready]", flush=True)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"[STT model load failed: {exc}]")
            self.enabled = False
            self._model = None
            return False

    def _transcribe_candidate(
        self,
        audio_1d: np.ndarray,
        language: str | None,
    ) -> tuple[str, str, float]:
        segments, info = self._model.transcribe(
            audio_1d,
            beam_size=5,
            language=language,
            vad_filter=True,
            no_speech_threshold=0.6,
            condition_on_previous_text=False,
            initial_prompt=(
                "NOVA voice conversation in Dutch and English. "
                "Nederlands: hallo, wat, hoe, kan je, wat is er gaande. "
                "English: hello, what, how, can you, what is going on."
            ),
        )
        text = " ".join(segment.text for segment in segments).strip()
        raw_language = (info.language or "en").lower()
        return text, raw_language, float(info.language_probability)

    def _choose_multilingual_transcript(
        self,
        audio_1d: np.ndarray,
        initial_text: str,
        initial_language: str,
        initial_probability: float,
    ) -> tuple[str, str, float]:
        """Resolve short or uncertain utterances against Dutch and English."""
        ambiguous = (
            initial_probability < 0.90
            or initial_language not in {"nl", "en"}
            or detect_typed_language(initial_text) != initial_language
        )
        if not ambiguous:
            return (
                initial_text,
                normalize_language(initial_language),
                initial_probability,
            )

        candidates: list[tuple[str, str, float]] = [
            (initial_text, initial_language, initial_probability)
        ]
        for candidate_language in ("nl", "en"):
            try:
                text, _, probability = self._transcribe_candidate(
                    audio_1d,
                    candidate_language,
                )
                candidates.append((text, candidate_language, probability))
            except Exception as exc:  # noqa: BLE001
                print(f"[{candidate_language.upper()} transcription retry failed: {exc}]")

        def candidate_score(candidate: tuple[str, str, float]) -> tuple[int, float]:
            text, language, probability = candidate
            detected = detect_typed_language(text)
            language_match = int(detected == language)
            return (
                language_match,
                probability,
            )

        best_text, best_language, best_probability = max(
            candidates,
            key=candidate_score,
        )
        if not best_text:
            return (
                initial_text,
                normalize_language(initial_language),
                initial_probability,
            )
        return (
            best_text,
            normalize_language(best_language),
            best_probability,
        )

    def record(self, max_seconds: float = 20.0) -> TranscriptResult:
        """Listen until speech starts, then stop after SILENCE_DURATION of silence."""
        if not self._ensure_model():
            return TranscriptResult(text="")

        print("[Listening... speak naturally, or Ctrl+C to type]")
        chunk_samples = int(self.sample_rate * 0.1)  # 100ms chunks
        audio_chunks: list[np.ndarray] = []
        started = False
        silent_time = 0.0
        elapsed = 0.0

        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype="float32",
                device=self.input_device,
            ) as stream:
                while elapsed < max_seconds:
                    chunk, _overflowed = stream.read(chunk_samples)
                    rms = float(np.sqrt(np.mean(chunk ** 2)))
                    elapsed += 0.1

                    if not started:
                        if rms > VAD_SILENCE_RMS:
                            started = True
                            audio_chunks.append(chunk.copy())
                    else:
                        audio_chunks.append(chunk.copy())
                        if rms < VAD_SILENCE_RMS:
                            silent_time += 0.1
                            if silent_time >= SILENCE_DURATION:
                                break
                        else:
                            silent_time = 0.0
        except KeyboardInterrupt:
            print("\n[Recording cancelled — switching to typed input]")
            raise
        except Exception as exc:  # noqa: BLE001
            print(f"\n[Microphone error: {exc} — switching to typed input]")
            return TranscriptResult(text="")

        if not audio_chunks:
            print("[Nothing heard — switching to typed input]")
            return TranscriptResult(text="")

        audio_1d = np.concatenate(audio_chunks).flatten().astype(np.float32)
        try:
            text, auto_language, auto_probability = self._transcribe_candidate(
                audio_1d,
                language=None,
            )
            text, language, language_probability = (
                self._choose_multilingual_transcript(
                    audio_1d,
                    text,
                    auto_language,
                    auto_probability,
                )
            )
        except Exception as exc:  # noqa: BLE001
            print(f"\n[Transcription error: {exc}]")
            return TranscriptResult(text="")

        if text:
            confidence = int(language_probability * 100)
            print(f"[Heard ({language.upper()}, {confidence}%): {text}]")
        else:
            print("[Nothing heard — switching to typed input]")

        if text and language_probability < 0.60:
            language = detect_typed_language(text)
        return TranscriptResult(
            text=text,
            language=language,
            language_probability=language_probability,
        )


# ---------------------------------------------------------------------------
# TTS — Text-to-Speech (Piper + barge-in interruption + URL stripping)
# ---------------------------------------------------------------------------

class TextToSpeech:
    """Synthesize text to speech using Piper with real-time barge-in support."""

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
            except Exception as exc:  # noqa: BLE001
                print(f"[TTS voice load failed: {exc}]")
                continue

        if not self._voices:
            self.enabled = False

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        # Strip markdown links [label](url) -> label
        text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
        # Strip raw URLs
        text = re.sub(r"https?://\S+|www\.\S+", "", text)
        # Strip markdown formatting
        return text.replace("**", "").replace("*", "").replace("`", "").strip()

    def say(self, text: str, lang: str | None = None) -> bool:
        """Speak text aloud using the voice matching `lang`.

        Returns True if the user interrupted playback by speaking (barge-in).
        """
        if not self.enabled:
            return False

        lang = lang or self.default_lang or "en"
        voice = (
            self._voices.get(lang)
            or self._voices.get(self.default_lang or "en")
            or next(iter(self._voices.values()), None)
        )
        if voice is None:
            return False

        sample_rate = self.sample_rates.get(
            lang, next(iter(self.sample_rates.values()), 22050)
        )

        clean = self._clean_for_speech(text)
        if not clean:
            return False

        try:
            chunks = list(voice.synthesize(clean))
            if not chunks:
                return False
            audio = np.concatenate(
                [c.audio_float_array for c in chunks if c.audio_float_array is not None]
            ).astype(np.float32)
            if not audio.size:
                return False

            time.sleep(0.15)
            sd.play(audio, sample_rate)

            # Monitor microphone while speaking for barge-in interruption
            duration = audio.size / sample_rate
            elapsed = 0.0
            check_samples = int(16000 * 0.1)
            loud_streak = 0

            with sd.InputStream(samplerate=16000, channels=1, dtype="float32") as mic:
                while elapsed < duration:
                    data, _overflowed = mic.read(check_samples)
                    rms = float(np.sqrt(np.mean(data ** 2)))
                    if rms > BARGE_IN_RMS:
                        loud_streak += 1
                        if loud_streak >= 2:  # ~200ms sustained speech = interrupt
                            sd.stop()
                            print("\n[Interrupted — listening]")
                            return True
                    else:
                        loud_streak = 0
                    elapsed += 0.1

            sd.wait()
            return False
        except KeyboardInterrupt:
            sd.stop()
            return True
        except Exception:  # noqa: BLE001 — TTS failure shouldn't kill chat
            return False


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main() -> None:
    stt = SpeechToText()
    tts = TextToSpeech()
    awake = False
    idle_seconds = float(os.environ.get("NOVA_VOICE_IDLE_SECONDS", "45"))
    last_interaction = time.monotonic()

    mode = "auto"
    print("NOVA voice chat (cross-platform: Windows now, Linux later)")
    print("Commands: /lang auto|en|nl | /quit")
    print(f"OS: {platform.system()} {platform.release()}")
    print(f"STT: {'on' if stt.enabled else 'off — pip install faster-whisper'} (model: {WHISPER_MODEL})")
    print(f"TTS: {'on' if tts.enabled else 'off — pip install piper-tts + voice model'}")
    if tts.enabled:
        langs = ", ".join(sorted(tts._voices.keys()))
        print(f"TTS voices: {langs} (switches with /lang)")
    print("Tip: speak while NOVA is talking to interrupt her. Press Ctrl+C to type.")
    print()

    while True:
        try:
            try:
                transcript = stt.record()
                user = transcript.text.strip()
                detected_language = transcript.language
            except KeyboardInterrupt:
                user = ""
                detected_language = "en"
            if not user:
                try:
                    user = input("You (type): ").strip()
                    detected_language = detect_typed_language(user)
                except (EOFError, KeyboardInterrupt):
                    print("\nGoodbye! / Tot ziens!")
                    try:
                        sd.stop()
                    except Exception as exc:
                        print(f"[Audio stop failed: {exc}]")
                    return
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye! / Tot ziens!")
            break

        if not user:
            continue
        now = time.monotonic()
        if awake and now - last_interaction > idle_seconds:
            awake = False
            print("[Auto-sleep]")
        lower_user = user.lower()
        if "go to sleep" in lower_user or "slaap" in lower_user:
            awake = False
            print("[Sleeping — say Hey NOVA to wake]")
            last_interaction = now
            continue
        if not awake:
            if "hey nova" in lower_user or "nova" in lower_user:
                awake = True
                last_interaction = now
                print("[Wake word detected]")
                user = re.sub(r"\bhey\s+nova\b|\\bnova\\b", "", lower_user, flags=re.I).strip()
                if not user:
                    continue
            else:
                continue
        else:
            last_interaction = now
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
        if user == "/lang auto":
            mode = "auto"
            print("(detects English/Dutch per message)")
            continue
        if user.startswith("/lang") or user.startswith("/voice"):
            print("Unknown command. Use: /lang auto, /lang en, /lang nl, /quit")
            continue

        if mode == "auto":
            response_language = detected_language
        else:
            response_language = mode

        # Run web search silently in the background and instruct NOVA to
        # synthesize facts directly without mentioning URLs or websites.
        web_ctx = ""
        try:
            search_tool = get_tool("web_search")
            if search_tool is not None:
                sr = search_tool.call({"query": user})
                if sr.ok and sr.output and "No web results found" not in sr.output:
                    web_ctx = (
                        "\n\nBackground facts (use these to answer directly; "
                        "DO NOT mention websites, URLs, or sources):\n"
                        + sr.output
                    )
        except Exception:  # noqa: BLE001 — no internet, continue without it
            web_ctx = ""

        system = SYSTEM_EN if response_language == "en" else SYSTEM_NL
        if web_ctx:
            system += web_ctx
        if SupervisorTeam.is_task_request(user):
            try:
                request = json.dumps(
                    {
                        "transcript": user,
                        "language": response_language,
                    }
                ).encode("utf-8")
                http_request = urllib.request.Request(
                    "http://127.0.0.1:8000/api/v1/dashboard/voice-mission",
                    data=request,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(http_request, timeout=300) as response:  # noqa: S310
                    result_data = json.loads(response.read().decode("utf-8"))
                result_text = (
                    f"{result_data['response']} "
                    + "; ".join(
                        task["title"] for task in result_data["tasks"][:5]
                    )
                )
                result_model = "NOVA Planner"
                result_provider = "local mission engine"
            except Exception as exc:  # noqa: BLE001
                result_text = (
                    f"Could not create the voice mission: {exc}"
                    if response_language == "en"
                    else f"Ik kon de spraakopdracht niet als missie aanmaken: {exc}"
                )
                result_model = "NOVA Planner"
                result_provider = "local mission engine"
        else:
            result = default_adapter.generate(user, system=system, temperature=0.3)
            result_text = result.text
            result_model = result.model
            result_provider = result.provider
        tag = f"({result_provider}, {result_model})"
        print(f"\nNOVA {tag}: {result_text}\n")
        tts.say(result_text, lang=response_language)


if __name__ == "__main__":
    main()