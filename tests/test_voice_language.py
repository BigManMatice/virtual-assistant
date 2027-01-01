"""Tests for voice language detection helpers."""

from scripts.chat_voice import (
    TranscriptResult,
    detect_typed_language,
    normalize_language,
)


def test_normalize_language_maps_dutch_variants() -> None:
    assert normalize_language("nl") == "nl"
    assert normalize_language("nl-BE") == "nl"
    assert normalize_language("en") == "en"
    assert normalize_language(None) == "en"


def test_detect_typed_language_recognizes_dutch() -> None:
    assert detect_typed_language("Hoe kan ik mijn dag plannen?") == "nl"


def test_detect_typed_language_recognizes_english() -> None:
    assert detect_typed_language("How can you help me plan my day?") == "en"


def test_detect_typed_language_recognizes_colloquial_dutch() -> None:
    assert detect_typed_language("Yo yo Nova, wat is er gaande") == "nl"


def test_detect_typed_language_recognizes_english_contraction() -> None:
    assert detect_typed_language("Wat's going on") == "en"


def test_transcript_result_is_structured() -> None:
    transcript = TranscriptResult(
        text="Hallo NOVA",
        language="nl",
        language_probability=0.98,
    )
    assert transcript.text == "Hallo NOVA"
    assert transcript.language == "nl"
