# AURA ONE

16 Sekunden, 1080 × 1920, 24 fps. Der Werkstattentwurf nutzte
`kilo-auto/free` für Script, Shotplan und redaktionelle Prüfung.
Der Gateway meldete bei allen drei abgeschlossenen Aufrufen jeweils
0,00 USD. Die Schritte liefen nacheinander und übergaben ihre sichtbaren
Ergebnisse an den nächsten Schritt.

Die Schnittfassung verwendet ein ImageGen-Produktmotiv, vier animierte
Ausschnitte und einen lokal synthetisierten Score; die überlebende Datei
führt ihn als Mono-Spur. Die Bewegung
entsteht beim FFmpeg-Render aus animierten Bildausschnitten. Gehäuse
und Produkt bleiben über die Schnitte identisch. Der Textentwurf
schlägt zusätzlich ein bewegtes Scharnier vor. Die Schnittfassung
ersetzt diese Produktbewegung durch Makrodetails und eine Annäherung.

| Frames bei 24 fps | Einstellung |
|---|---|
| 0–71 | Licht und Oberfläche am Ohrhörer |
| 72–143 | Makro des Gehäuses und der Ladeflächen |
| 144–263 | Gemeinsames Produktbild |
| 264–383 | Produktansicht mit dem Titel AURA ONE |

Die Exportfassung wurde im Studio vollständig abgespielt. Nach der
ersten Tonmessung wurde die Audiospur in der Timeline um 6 dB angehoben
und erneut gerendert. Die überlebende Endfassung ist 16,708 s lang und
misst −20,0 LUFS integriert bei einem True Peak von −10,4 dBFS; die
Audiospur ist mono bei 96 kHz. Vier Videoclips und eine Tonspur liegen
in Timeline-Revision 7.

**Reparaturhinweis:** Bei der Temp-Bereinigung am 05.12.2026 wurden die
fünf QA-Assets und der ursprüngliche Render versehentlich gelöscht. Die
Assets wurden aus der überlebenden Endfassung neu geschnitten; der neue
Render ist mit dieser Endfassung byte-identisch, nicht mit dem verlorenen
Original `d5e13…`. Eine unveränderliche Kopie liegt unter
`artifacts/productions/aura_one_qa_repair/` mit SHA256SUMS und Messwerten.
[Reparatur-Evidenz](AURA_QA_REPAIR.md)

[Studio-Wiedergabe](aura-one-studio.png) ·
[Kontaktbogen](aura-one-contact-sheet.jpg) ·
[Provider-, Timeline- und Rendernachweis](aura-one-evidence.json)

## Reproduktion

Erzeuge die vier Videoclips und die WAV-Datei aus
`assets/graphics/aura_one_hero.png` mit
`.\.venv\Scripts\python.exe scripts/production/aura_one.py --out .tmp/aura-one-shots`.
Importiere sie in eine 1080 × 1920 Sequenz mit 24 fps. Lege die vier
Videoclips auf die Frames 0, 72, 144 und 264. Lege den Score auf Frame 0,
stelle +6 dB ein und rendere.

## ImageGen-Prompt

> Use case: ads-marketing. Create a single original premium industrial-design product photograph for a fictional 16-second 9:16 AURA ONE launch film. Vertical portrait composition. A satin charcoal gently rounded, hinged precision-machined earbud case sits open on a low dark slate pedestal, and precisely two matching stemless matte-black earbuds with silicone tips are hovering in a physically plausible, balanced arrangement just above the wells like a staged product-photo exploder. Make this an original product design, no existing brand resemblance, with subtle machined concave circles and small graphite surfaces. The product grouping is centered slightly below center, generous dark negative space above for separately composited typography, ample crop room on both sides. Restrained boutique audio art direction, almost black backdrop, soft white strip-box edge reflection tracing the product, very subtle cool slate-blue rim and warm graphite pedestal. True shadow detail, clean specular highlights, understated contrast, tactile micro-texture, studio macro lens detail. Premium restrained still-life, visually clear and legible at thumbnail size. No human hands, no additional accessories, no text, no marks, no logos, no watermark, no frame or borders, no neon.

Verwendet wurde das integrierte ImageGen-Werkzeug.
