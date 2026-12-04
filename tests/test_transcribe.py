#!/usr/bin/env python
"""
Tests für scripts/transcribe.py - Faster Whisper Transkription
"""

import json
import os
import sys
import tempfile
from pathlib import Path

# Add scripts to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import pytest


def test_transcribe_module_exists():
    """Test dass das transcribe Modul existiert und importiert werden kann."""
    import transcribe
    assert hasattr(transcribe, 'transcribe_audio')


def test_transcribe_returns_word_level_timestamps():
    """Test dass die Transkription Wort-Level Timestamps zurückgibt."""
    import transcribe

    # Wir testen mit einer existierenden Audiodatei
    audio_path = "output/voiceover.mp3"
    if not os.path.exists(audio_path):
        pytest.skip(f"Audio file {audio_path} not found")

    result = transcribe.transcribe_audio(audio_path)

    # Prüfe Struktur
    assert isinstance(result, list), "Result should be a list of words"
    assert len(result) > 0, "Should have at least one word"

    # Jedes Wort muss start, end, text, confidence haben
    for word in result:
        assert 'start' in word, "Word must have 'start' timestamp"
        assert 'end' in word, "Word must have 'end' timestamp"
        assert 'text' in word, "Word must have 'text'"
        assert 'confidence' in word, "Word must have 'confidence'"

        assert isinstance(word['start'], float), "start must be float"
        assert isinstance(word['end'], float), "end must be float"
        assert isinstance(word['text'], str), "text must be string"
        assert isinstance(word['confidence'], float), "confidence must be float"

        assert word['start'] >= 0, "start must be >= 0"
        assert word['end'] > word['start'], "end must be > start"
        assert 0 <= word['confidence'] <= 1, "confidence must be 0-1"


def test_transcribe_output_format():
    """Test dass das Output-Format für Remotion Captions kompatibel ist."""
    import transcribe

    audio_path = "output/voiceover.mp3"
    if not os.path.exists(audio_path):
        pytest.skip(f"Audio file {audio_path} not found")

    result = transcribe.transcribe_audio(audio_path)

    # Teste dass es als JSON serialisierbar ist
    json_str = json.dumps(result)
    assert json_str is not None

    # Deserialisieren und prüfen
    parsed = json.loads(json_str)
    assert parsed == result


def test_transcribe_saves_to_file():
    """Test dass die Transkription in eine Datei gespeichert werden kann."""
    import transcribe

    audio_path = "output/voiceover.mp3"
    if not os.path.exists(audio_path):
        pytest.skip(f"Audio file {audio_path} not found")

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        temp_path = f.name

    try:
        transcribe.transcribe_audio(audio_path, output_path=temp_path)

        # Prüfe dass Datei existiert und gültiges JSON ist
        assert os.path.exists(temp_path), "Output file should exist"

        with open(temp_path, 'r') as f:
            data = json.load(f)

        assert isinstance(data, list), "Saved data should be list"
        assert len(data) > 0, "Should have words"

    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_transcribe_with_model_parameter():
    """Test dass man das Modell angeben kann (base.en, small.en, etc.)."""
    import transcribe

    audio_path = "output/voiceover.mp3"
    if not os.path.exists(audio_path):
        pytest.skip(f"Audio file {audio_path} not found")

    # Test mit base.en (schnellstes Modell)
    result = transcribe.transcribe_audio(audio_path, model="base.en")
    assert isinstance(result, list)
    assert len(result) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])