# aura_one_commercial

## Meta
- source: artifacts\productions\aura_one_commercial.mp4
- analyzed_at: 2026-12-04T19:10:23.924835+00:00
- duration_s: 16.708
- resolution: 1080x1920
- fps: 24.0
- video_codec: h264
- audio_codec: aac
- bitrate_kbps: 1199.6

## Style DNA
- shot_count: 1
- cut_rate_per_min: 0.0
- avg_shot_s: 16.708
- motion_energy: 0.528
- y_mean: 32.18
- u_mean: 132.28
- v_mean: 124.32
- saturation_mean: 6.62
- loudness_lufs: -20.0

## Shots
1. 0.00-16.71s (16.71s) keyframe=keyframes/shot_01.jpg

## Interpretation
- method_guess: programmatic_motion_graphics
- confidence: medium
- evidence: vertikales Format (Social-Video)
- evidence: sehr geringe Bilddifferenz zwischen Frames
- evidence: moderate Sättigung, grafische Flächen
- evidence: ruhiger Schnittrhythmus

## Uncertainties
- Shot-Erkennung basiert auf Frame-Differenzen; weiche Überblendungen können fehlen.
- Produktionsmethode ist eine Heuristik, keine verifizierte Klassifikation.
- Farbmittelwerte sind über den gesamten Film gemittelt, nicht pro Shot.

## Reconstruction Blueprint
1. Beat-Struktur aus den Shot-Dauern übernehmen (Schnittrhythmus beibehalten).
2. Farbpalette und Kontrast aus den gemessenen Mittelwerten ableiten.
3. Eigene Assets mit identischen Bildformaten pro Shot erzeugen.
4. Audiobett neu produzieren und auf die gemessene Loudness normalisieren.
5. Ergebnis gegen Shot-Anzahl und Schnittrate prüfen.
