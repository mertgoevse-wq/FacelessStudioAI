# Google Flow im Studio · zwei echte Filme · 09.12.2026

**Status:** Der persistente Flow-Browser ist mit dem Google-Konto des Nutzers
angemeldet. Nach der E-Mail verlangte Google einen Passkey und danach eine
Telefonbestätigung; der Nutzer hat sie einmalig bestätigt. Das Passwort wurde
nicht eingegeben. Die Sitzung liegt nur lokal in `data/flow-profile`
(gitignored) und überlebt den Wechsel von sichtbarem zu headless Chromium.

**Automation.** Das Studio-Panel bedient Flow über den loopback-only Browser:
`start`, `screenshot`, `click`, `type`, `key`, `goto`, `scroll`, `import`,
`close` und `status`. Der Download selbst ist ein Klick auf das Download-Icon
in Flow; `import` liest danach `data/flow-downloads`. Agenten können damit einen Prompt in das
Flow-Eingabefeld tippen, Enter drücken, auf 100 % warten, den Clip als 720p
laden und über den normalen Medienimport ins Studio holen. Die
Generierungseinstellungen werden im Flow-Menü gesetzt: 9:16 oder 16:9, 720p,
8 s, 1-mal. Flow hat keine dokumentierte Agenten-API; das ist UI-Automation,
kein API-Ersatz. Google kann jederzeit eine neue Passkey- oder Telefonprüfung
verlangen.

## Zwei Filme

| Film | Datei | Dauer | Auflösung | Modell | Stimme | QC |
|---|---|---|---|---|---|---|
| Keramiktasse, Produktstudie | `artifacts/productions/showcase-flow-cup-2026-12-09.mp4` | 8,04 s | 720×1280, 24 fps | Flow Omni 1.2 Flash | `piper:en_GB-alan-medium`, poliert | 5/5 |
| Noir-Straße, Figur | `artifacts/productions/showcase-flow-noir-2026-12-09.mp4` | 8,04 s | 1280×720, 24 fps | Flow Omni 1.2 Flash | `piper:en_GB-alan-medium`, poliert | 5/5 |

| Messwert | Tasse | Noir |
|---|---|---|
| Bytes | 2.663.941 | 4.260.974 |
| SHA256 | `992b7dd7fc6d15c679a5a6ff5d11b90cf3bd0578d108836df8645e1df2640461` | `e385357430a8dd6ee35a572a774ec4d988ce24a3945c183aa91735c5b475b600` |
| Loudness / True Peak | −15,99 LUFS / −4,21 dBTP | −16,11 LUFS / −3,70 dBTP |
| Flow-Quelle | `flow-cup-source-2026-12-09.mp4`, 3.660.159 B, SHA256 `84f7aef8…` | `flow-noir-source-2026-12-09.mp4`, 5.744.654 B, SHA256 `ffc26a50…` |
| Asset | `asset_1881b9ca747d` | `asset_c9baea8630c8` |
| Flow-Edit | `c6c91ef2-94fb-4f2e-8df6-069ed5612da3` | `0f6bd354-5cd9-43a0-9b8d-64909a440119` |
| Kontaktblatt | `showcase-flow-cup-2026-12-09-contact.png` | `showcase-flow-noir-2026-12-09-contact.png` |

**Credits.** Jeder Clip zeigte 24 Guthabenpunkte für 8 s, 720p, 1-mal. Beide
Läufe zusammen: 48 angezeigte Punkte. Es wurde nichts gekauft und kein
hochskaliertes 1080p/4K heruntergeladen. In Flow ist 720p „Originalgröße“;
1080p und 4K sind ausdrücklich „Hochskaliert“.

**Projekt.** Beide Clips liegen im Flow-Projekt
`5e53595f-bac3-4842-b9e7-341239ca54f7`, nicht in der Studio-Timeline. Die
Montage mit Stimme und Bett lief lokal über FFmpeg; der Flow-Originalclip
bleibt als Quelle erhalten.

## Flow-Prompts

Tasse:

> Cinematic product film: a matte cream ceramic cup on a dark stone table,
> steam rising slowly, warm side light from the left, deep soft shadows, slow
> orbit around the cup, macro details of the clay glaze, shallow depth of
> field, subtle film grain, no text, no logos, no hands.

Noir:

> Cinematic film noir: a rain-slick city street at night, one warm streetlamp
> cutting through low fog, wet asphalt reflections, a lone figure in a trench
> coat walks away from camera, slow dolly in, high contrast black and white,
> deep shadows, fine 35mm grain, no text, no logos.

## Stimmen und Mix

- `scripts/studio/voice_polish.py` poliert die Piper-Aufnahme: Highpass 90 Hz,
  Präsenz bei 3 kHz, Absenkung bei 280 Hz und 7,2 kHz, 2:1-Kompressor, eine
  23-ms-Raumreflexion bei 3 %, Limiter, `loudnorm` auf −16 LUFS, 48 kHz.
- Der Helfer ist in `narration.synthesize` eingebunden und läuft für neue
  lokale Takes standardmäßig; `FACELESS_VOICE_POLISH=0` schaltet ihn ab.
  Eine laufende Studio-Instanz lädt die Änderung erst nach einem Neustart.
- Tasse: „Some moments need no words. Warmth, clay, and light. Faceless
  Studio.“ (7,651 s), Start bei 200 ms; Flow-Stereo bei 0,22, Bett
  `product-pulse` bei 0,18.
- Noir: „One light stays on. Follow it. Faceless Studio.“ (5,376 s), Start bei
  700 ms; Flow-Stereo bei 0,28, Bett `room-tone` bei 0,18.
- `whisper-base` hört im Mix und in der Einzelzeile am Ende „Faceless Studio
  though“. Das ist ein Whisper-Fehler am weichen Auslauf der Marke, kein
  zusätzliches Wort im Skript. Es gab keinen menschlichen Hörtest.
- Die erste Noir-Zeile war „The city keeps one light on“. Whisper hörte
  „sissy“ statt „city“; die Zeile wurde deshalb zu „One light stays on“
  geändert.

## Analyse

**Was Flow besser macht.** Beide Clips halten Subjekt, Licht und Bewegung über
alle acht Sekunden. Die Tasse bleibt dieselbe Tasse, der Dampf steigt
plausibel, die Kamera orbitet langsam. Die Noir-Straße hält Straßenlampe,
Nebel, nasse Reflexe und die Figur; die vier Kontaktframes zeigen keine
Springe. Das ist deutlich näher an einer fotorealistischen Produktion als der
lokale Code-Film.

**Grenzen.** 720p ist die native Flow-Auflösung; 1080p und 4K sind Upscales.
Es gibt keinen API-Vertrag, keine Garantie auf eine dauerhaft angemeldete
Sitzung und keine Figuren-Kontinuität über verschiedene Clips. Ein
menschlicher Seh- und Hörtest steht aus; belegt sind vier Frames pro Film,
FFprobe, QC und Whisper. Die Stimme ist poliertes Piper, kein geklontes
menschliches Sprechen.

**Verworfener Weg.** Der lokale Code-Film-Noir lief mit ca. 17 s/Frame; 144
Frames hätten rund 40 Minuten gebraucht und das 40-Minuten-Fenster des
Produktionsrequests wäre knapp gerissen. Der Lauf wurde nach sechs Frames
gestoppt. Flow lieferte den Noir-Clip in etwa einer Minute und in sichtbar
höherer Qualität. Der Code-Film bleibt für den Filz-Werbespot im Einsatz.

## Reproduktion

1. Studio auf `http://127.0.0.1:8143` öffnen, Production Draft → Google Flow.
2. Browser starten (`headless` ist in Ordnung, solange das Profil angemeldet
   ist) und prüfen, dass das Projekt und der Account-Avatar sichtbar sind.
3. Im Flow-Menü 9:16 oder 16:9, 720p, 8 s, 1-mal wählen; Prompt ins Feld
   tippen, Enter. Bei 100 % die Kachel öffnen, Download-Icon → 720p
   („Originalgröße“), dann `import`.
4. Flow-Quelle und Stimme/Bett mit FFmpeg montieren; `film_qc.audit` und
   `film_qc.write_report` ausführen; Kontaktblatt und Evidenz schreiben.
5. Wenn Google erneut nach einem Passkey fragt: sichtbaren Browser starten
   und die Telefonbestätigung einmalig vom Nutzer geben lassen.

## Sicherheit

- Das Google-Passwort wurde im Chat genannt. Es wurde für die Anmeldung nicht
  gebraucht, aber es sollte nach dieser Sitzung geändert werden.
- `data/flow-profile` enthält die Sitzungscookies. Es ist lokal und
  gitignored; nicht teilen, nicht committen.
- Der Browser startet ohne Anti-Detection-Flag; die Google-Anmeldung war
  normal, die Telefonbestätigung kam vom Nutzer.
- Kein Kauf, kein bezahltes Upscale, keine Umgehung von Flow-Einstellungen.
- Die Evidenz enthält keine Zugangsdaten, keine E-Mail-Adresse und kein
  Passwort.

## Belege

- `artifacts/productions/showcase-flow-cup-2026-12-09.evidence.json`
- `artifacts/productions/showcase-flow-noir-2026-12-09.evidence.json`
- `artifacts/productions/showcase-flow-cup-2026-12-09.mp4.qc.json`
- `artifacts/productions/showcase-flow-noir-2026-12-09.mp4.qc.json`
- `docs/mission/flow-cup-download-2026-12-09.png` (720p = Originalgröße,
  1080p/4K = Hochskaliert)
- `docs/mission/flow-headless-session-2026-12-09.png` (angemeldetes Profil,
  headless)
- `docs/mission/flow-noir-edit-2026-12-09.png`
- `docs/mission/showcase-flow-cup-2026-12-09-contact.png`
- `docs/mission/showcase-flow-noir-2026-12-09-contact.png`
