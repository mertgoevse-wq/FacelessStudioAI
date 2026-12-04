#!/usr/bin/env python
"""
Faster Whisper Transkription für wortgenaue Untertitel mit kinetischer Typografie.
Verwendet faster-whisper für schnelle, genaue Transkription auf CPU/GPU.
"""

import json
import os
import sys

# faster-whisper import
try:
    from faster_whisper import WhisperModel
except ImportError:
    print("ERROR: faster-whisper not installed. Run: pip install faster-whisper==1.0.0")
    sys.exit(1)


def transcribe_audio(
    audio_path: str,
    model: str = "base.en",
    output_path: str | None = None,
    language: str = "en",
    beam_size: int = 5,
    word_timestamps: bool = True,
) -> list:
    """
    Transkribiert eine Audiodatei und gibt Wort-Level Timestamps zurück.

    Args:
        audio_path: Pfad zur Audiodatei (MP3, WAV, etc.)
        model: Whisper Modell (tiny.en, base.en, small.en, medium.en, large-v3)
        output_path: Optionaler Pfad für JSON Output
        language: Sprache der Transkription (ISO 639-1)
        beam_size: Beam size für Decoding
        word_timestamps: Ob Wort-Level Timestamps generiert werden sollen

    Returns:
        Liste von Dictionaries mit: start, end, text, confidence
        Kompatibel mit Remotion Caption Format (startMs, endMs, text, confidence, timestampMs)
    """

    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    print(f"Loading Whisper model: {model}...")
    # CPU/GPU auto-detection
    model_instance = WhisperModel(model, device="auto", compute_type="auto")

    print(f"Transcribing: {audio_path}")
    segments, info = model_instance.transcribe(
        audio_path,
        language=language,
        beam_size=beam_size,
        word_timestamps=word_timestamps,
        vad_filter=True,  # Voice Activity Detection für sauberere Segmente
        vad_parameters={"min_silence_duration_ms": 500},
    )

    print(f"Detected language: {info.language} (probability: {info.language_probability:.2f})")

    # Sammle alle Wörter mit Timestamps
    words_result = []

    for segment in segments:
        if segment.words:
            for word in segment.words:
                start = round(word.start, 3)
                end = round(word.end, 3)
                # Ensure end > start (faster-whisper can return equal timestamps for very short words)
                if end <= start:
                    end = start + 0.001
                word_data = {
                    "start": start,
                    "end": end,
                    "text": word.word,
                    "confidence": round(word.probability, 3),
                }
                words_result.append(word_data)
        else:
            # Fallback: Wenn keine Wort-Timestamps, Segment als ganzes Wort behandeln
            word_data = {
                "start": round(segment.start, 3),
                "end": round(segment.end, 3),
                "text": segment.text.strip(),
                "confidence": round(segment.avg_logprob, 3) if segment.avg_logprob else 0.5,
            }
            words_result.append(word_data)

    print(f"Transcription complete: {len(words_result)} words")

    # Speichere in Datei falls gewünscht
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(words_result, f, ensure_ascii=False, indent=2)
        print(f"Captions saved to: {output_path}")

    return words_result


def convert_to_remotion_format(words: list) -> list:
    """
    Konvertiert das interne Word-Format in Remotion Caption Format.

    Remotion Caption Type:
    {
      text: string;
      startMs: number;
      endMs: number;
      timestampMs: number | null;
      confidence: number | null;
      pageBreakAfter?: boolean;
    }
    """
    remotion_captions = []

    for word in words:
        caption = {
            "text": word["text"],
            "startMs": int(word["start"] * 1000),
            "endMs": int(word["end"] * 1000),
            "timestampMs": int((word["start"] + word["end"]) / 2 * 1000),
            "confidence": word["confidence"],
        }
        remotion_captions.append(caption)

    return remotion_captions


def save_remotion_captions(words: list, output_path: str) -> None:
    """Speichert Captions im Remotion-kompatiblen Format."""
    remotion_format = convert_to_remotion_format(words)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(remotion_format, f, ensure_ascii=False, indent=2)
    print(f"Remotion captions saved to: {output_path}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Faster Whisper Transkription für Remotion Captions")
    parser.add_argument("audio_path", nargs="?", default="output/voiceover.mp3", help="Pfad zur Audiodatei")
    parser.add_argument("-m", "--model", default="base.en", help="Whisper Modell (tiny.en, base.en, small.en, medium.en, large-v3)")
    parser.add_argument("-o", "--output", default="output/captions.json", help="Output JSON Pfad")
    parser.add_argument("--remotion-output", default="output/captions_remotion.json", help="Remotion-format Output Pfad")
    parser.add_argument("-l", "--language", default="en", help="Sprache (ISO 639-1)")

    args = parser.parse_args()

    try:
        # Transkription durchführen
        words = transcribe_audio(
            audio_path=args.audio_path,
            model=args.model,
            output_path=args.output,
            language=args.language,
        )

        # Auch im Remotion-Format speichern
        save_remotion_captions(words, args.remotion_output)

        print("\n✅ Transcription complete!")
        print(f"   Words: {len(words)}")
        print(f"   Standard format: {args.output}")
        print(f"   Remotion format: {args.remotion_output}")

    except Exception as e:  # noqa: BLE001
        print(f"❌ Error: {e}")
        sys.exit(1)