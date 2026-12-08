"""Verify local neural voice discovery, pacing and narration routing."""

from __future__ import annotations

import json
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from studio import narration, voice
from studio.voice import VoiceInfo


def write_wav(path: Path, seconds: float = 1.0, rate: int = 22050) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(rate * seconds))


def info(key: str = "de_DE-thorsten-medium", language: str = "de") -> VoiceInfo:
    return VoiceInfo(
        key=key, path=Path(f"{key}.onnx"), name="Test", language=language,
        gender="m", speakers=1, sample_rate=22050,
    )


class FakeEngine:
    class config:
        sample_rate = 22050

    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def synthesize(self, text, syn_config=None):
        self.calls.append((text, syn_config))
        samples = np.zeros(2205, dtype="<i2")
        return [SimpleNamespace(audio_int16_bytes=samples.tobytes())]


def test_installed_voices_read_the_model_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "engine_available", lambda: True)
    folder = tmp_path / "vits-piper-de_DE-thorsten-medium"
    folder.mkdir()
    (folder / "de_DE-thorsten-medium.onnx").write_bytes(b"model")
    (folder / "de_DE-thorsten-medium.onnx.json").write_text(json.dumps({
        "audio": {"sample_rate": 22050},
        "num_speakers": 1,
        "language": {"family": "de"},
        "espeak": {"voice": "de"},
    }), encoding="utf-8")
    (tmp_path / "scratch").mkdir()

    monkeypatch.setenv("FACELESS_VOICE_DIR", str(tmp_path))
    voices = voice.installed()

    assert [item.id for item in voices] == ["piper:de_DE-thorsten-medium"]
    assert voices[0].label == "Thorsten · Deutsch (männlich, neural)"
    assert voices[0].sample_rate == 22050
    assert voice.find("piper:de_DE-thorsten-medium") == voices[0]


def test_installed_voices_are_empty_without_the_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "engine_available", lambda: False)
    folder = tmp_path / "vits-piper-de_DE-thorsten-medium"
    folder.mkdir()
    (folder / "de_DE-thorsten-medium.onnx").write_bytes(b"model")
    (folder / "de_DE-thorsten-medium.onnx.json").write_text(
        json.dumps({"audio": {"sample_rate": 22050}, "language": {"family": "de"}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("FACELESS_VOICE_DIR", str(tmp_path))

    assert voice.installed() == []


def test_installed_voices_put_the_best_quality_first(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "engine_available", lambda: True)
    for key, rate in (("de_DE-eva_k-x_low", 16000), ("de_DE-thorsten-medium", 22050)):
        folder = tmp_path / f"vits-piper-{key}"
        folder.mkdir()
        (folder / f"{key}.onnx").write_bytes(b"model")
        (folder / f"{key}.onnx.json").write_text(json.dumps({
            "audio": {"sample_rate": rate}, "num_speakers": 1, "language": {"family": "de"},
        }), encoding="utf-8")

    monkeypatch.setenv("FACELESS_VOICE_DIR", str(tmp_path))

    assert [item.key for item in voice.installed()] == [
        "de_DE-thorsten-medium", "de_DE-eva_k-x_low",
    ]


def test_a_frozen_build_reads_voice_models_next_to_the_executable(tmp_path, monkeypatch):
    monkeypatch.delenv("FACELESS_VOICE_DIR", raising=False)
    monkeypatch.setattr(voice, "is_frozen", lambda: True)
    monkeypatch.setattr(voice.sys, "executable", str(tmp_path / "FacelessStudioAI-Portable.exe"))

    assert voice.voice_root() == tmp_path / "models" / "voice"


def test_catalog_models_resolve_to_installable_archives():
    for key in voice.CATALOG:
        assert voice.model_url(key).endswith(f"/vits-piper-{key}.tar.bz2")


def test_german_ordinals_do_not_split_the_date():
    parts = voice.split_sentences(
        "Am 3. Oktober öffnet das Studio. Der 1. Januar ist frei. "
        "Sie wohnt in der Nr. 5. Danach ist Ruhe. Das kostet 3. Mal sehen."
    )
    assert [item[0] for item in parts] == [
        "Am 3. Oktober öffnet das Studio.",
        "Der 1. Januar ist frei.",
        "Sie wohnt in der Nr. 5.",
        "Danach ist Ruhe.",
        "Das kostet 3.",
        "Mal sehen.",
    ]


def test_mal_continues_only_after_zum_beim_am_or_das():
    parts = voice.split_sentences(
        "Ich war zum 3. Mal dort. Danach ging ich. Das kostet 3. Mal sehen."
    )
    assert [item[0] for item in parts] == [
        "Ich war zum 3. Mal dort.",
        "Danach ging ich.",
        "Das kostet 3.",
        "Mal sehen.",
    ]


def test_a_closing_quote_still_ends_a_sentence():
    parts = voice.split_sentences("„Halt.“ Dann geht es weiter.")
    assert [item[0] for item in parts] == ["„Halt.“", "Dann geht es weiter."]


def test_sentences_keep_abbreviations_and_pause_longer_between_paragraphs():
    parts = voice.split_sentences(
        "Das ist z. B. ein Test. Geht es weiter?\n\nEin neuer Absatz."
    )
    assert [item[0] for item in parts] == [
        "Das ist z. B. ein Test.", "Geht es weiter?", "Ein neuer Absatz.",
    ]
    assert parts[0][1] == 360
    assert parts[1][1] > 600
    assert parts[2][1] == 360


def test_a_long_sentence_is_split_at_a_comma():
    sentence = "Am Hafen " + ", ".join(["zieht das Wasser an den Tauen"] * 14) + "."
    parts = voice.split_sentences(sentence)
    assert len(parts) > 1
    assert all(len(item[0]) <= voice._MAX_SENTENCE_CHARS for item in parts)


def test_rate_maps_onto_the_length_scale():
    assert voice._length_scale(voice.DEFAULT_RATE) == 1.0
    assert voice._length_scale(310) == 0.65
    assert voice._length_scale(80) == 1.75


def test_synthesize_paces_sentences_and_writes_the_raw_rate(tmp_path, monkeypatch):
    engine = FakeEngine()
    monkeypatch.setattr(voice, "installed", lambda: [info()])
    monkeypatch.setattr(voice, "_load_voice", lambda _info: engine)
    monkeypatch.setattr(
        voice, "_synthesis_config",
        lambda length_scale, _info: SimpleNamespace(length_scale=length_scale),
    )
    monkeypatch.setattr(voice, "master", lambda source, target: False)
    output = tmp_path / "take.wav"

    voice.synthesize(
        "Erster Satz. Zweiter Satz!\n\nDritter Absatz.", output,
        voice_id="piper:de_DE-thorsten-medium",
    )

    assert [text for text, _config in engine.calls] == [
        "Erster Satz.", "Zweiter Satz!", "Dritter Absatz.",
    ]
    tempos = [config.length_scale for _text, config in engine.calls]
    assert len(set(tempos)) > 1
    with wave.open(str(output), "rb") as handle:
        assert handle.getframerate() == 22050
        frames = handle.getnframes()
    speech = 3 * 2205
    pauses = 120 + 360 + 620 + 360 + 240
    assert frames == speech + int(22050 * pauses / 1000)


def test_synthesize_reports_a_missing_voice(tmp_path, monkeypatch):
    monkeypatch.setattr(voice, "installed", list)
    try:
        voice.synthesize("Hallo.", tmp_path / "take.wav", voice_id="piper:missing")
    except voice.VoiceError as error:
        assert "not installed" in str(error)
    else:
        raise AssertionError("a missing voice must not synthesize")


def test_the_master_chain_measures_loudness_after_the_cleanup(monkeypatch):
    calls = []

    def run(command, **_kwargs):
        calls.append(command)
        return SimpleNamespace(returncode=0, stderr='{"input_i": "-15.7", "input_tp": "-2.0"}', stdout="")

    monkeypatch.setattr(voice.subprocess, "run", run)
    measured = voice._measured_loudnorm("ffmpeg", Path("take.wav"))

    chain = calls[0][calls[0].index("-af") + 1]
    assert chain.startswith(voice._PRE_CHAIN)
    assert "measured_I=-15.7" in measured


def test_mastering_keeps_the_take_when_ffmpeg_is_missing(tmp_path, monkeypatch):
    source = tmp_path / "raw.wav"
    write_wav(source)
    monkeypatch.setattr(voice.shutil, "which", lambda _name: None)

    assert voice.master(source, tmp_path / "mastered.wav") is False
    assert source.is_file()


def test_default_voice_follows_the_script_language(monkeypatch):
    german = info("de_DE-thorsten-medium", "de")
    english = info("en_US-lessac-medium", "en")
    monkeypatch.setattr(narration.speech, "installed", lambda: [german, english])

    assert narration.default_voice("Der Hafen und das Wasser sind still.") == german.id
    assert narration.default_voice("The harbour and the water are still.") == english.id
    assert narration.detect_language("42 · 17 · 99") == ""


def test_default_voice_uses_sapi_for_a_language_without_a_neural_voice(monkeypatch):
    german = info("de_DE-thorsten-medium", "de")
    monkeypatch.setattr(narration.speech, "installed", lambda: [german])
    monkeypatch.setattr(narration, "_sapi_voices", lambda: [{
        "id": "sapi:english", "name": "English · SAPI", "engine": "sapi", "language": "en-US",
    }])

    assert narration.default_voice("The harbour and the water are still.") == "sapi:english"


def test_synthesize_routes_the_neural_voice_and_returns_its_engine(tmp_path, monkeypatch):
    calls: dict[str, object] = {}

    def neural(text, output, *, voice_id, rate):
        calls.update(text=text, voice_id=voice_id, rate=rate)
        Path(output).write_bytes(b"\0" * 4096)

    def sapi(*_args, **_kwargs):
        raise AssertionError("SAPI must not run when a neural voice is selected")

    monkeypatch.setattr(narration.speech, "installed", lambda: [info()])
    monkeypatch.setattr(narration.speech, "synthesize", neural)
    monkeypatch.setattr(narration, "_sapi_synthesize", sapi)

    engine = narration.synthesize(
        "Der Hafen liegt still.", tmp_path / "take.wav", voice="piper:de_DE-thorsten-medium",
    )

    assert engine == "piper"
    assert calls == {
        "text": "Der Hafen liegt still.",
        "voice_id": "piper:de_DE-thorsten-medium",
        "rate": narration.DEFAULT_RATE,
    }


def test_automatic_narration_falls_back_to_sapi_when_the_neural_voice_fails(tmp_path, monkeypatch):
    calls: dict[str, object] = {}

    def broken(*_args, **_kwargs):
        raise voice.VoiceError("The neural voice could not be loaded (RuntimeError).")

    def sapi(text, output, *, voice, rate):
        calls.update(voice=voice)
        write_wav(Path(output))

    monkeypatch.setattr(narration.speech, "installed", lambda: [info()])
    monkeypatch.setattr(narration.speech, "synthesize", broken)
    monkeypatch.setattr(narration, "_sapi_voice_for", lambda _text: "sapi:HKEY\\german")
    monkeypatch.setattr(narration, "_sapi_synthesize", sapi)
    monkeypatch.setattr(narration.speech, "master_in_place", lambda _target: None)

    engine = narration.synthesize("Ein Satz.", tmp_path / "take.wav")

    assert engine == "sapi"
    assert calls["voice"] == "HKEY\\german", "a Piper id must never reach SAPI"


def test_a_crashed_neural_session_becomes_a_voice_error(tmp_path, monkeypatch):
    class BrokenEngine:
        config = SimpleNamespace(sample_rate=22050)

        def synthesize(self, _text, syn_config=None):
            raise RuntimeError("onnx session failed")

    monkeypatch.setattr(voice, "find", lambda _voice_id: info())
    monkeypatch.setattr(voice, "_load_voice", lambda _info: BrokenEngine())
    monkeypatch.setattr(voice, "master", lambda _source, _target: False)

    try:
        voice.synthesize("Ein Satz.", tmp_path / "take.wav", voice_id="piper:de_DE-thorsten-medium")
    except voice.VoiceError as error:
        assert "RuntimeError" in str(error)
    else:
        raise AssertionError("an engine crash must become a VoiceError for the SAPI fallback")


def test_an_explicitly_selected_voice_does_not_silently_fall_back(tmp_path, monkeypatch):
    def broken(*_args, **_kwargs):
        raise voice.VoiceError("The neural voice could not be loaded (RuntimeError).")

    monkeypatch.setattr(narration.speech, "synthesize", broken)

    try:
        narration.synthesize(
            "Ein Satz.", tmp_path / "take.wav", voice="piper:de_DE-thorsten-medium",
        )
    except narration.NarrationError as error:
        assert "could not be loaded" in str(error)
    else:
        raise AssertionError("an explicitly selected broken voice must not fall back")


def test_synthesize_routes_a_sapi_voice_without_its_prefix(tmp_path, monkeypatch):
    calls: dict[str, object] = {}

    def sapi(text, output, *, voice, rate):
        calls.update(text=text, voice=voice, rate=rate)
        write_wav(Path(output))

    monkeypatch.setattr(narration, "_sapi_synthesize", sapi)
    monkeypatch.setattr(narration.speech, "master_in_place", lambda _target: None)

    engine = narration.synthesize(
        "Ein Satz.", tmp_path / "take.wav", voice="sapi:HKEY\\voice", rate=170,
    )

    assert engine == "sapi"
    assert calls == {"text": "Ein Satz.", "voice": "HKEY\\voice", "rate": 170}
