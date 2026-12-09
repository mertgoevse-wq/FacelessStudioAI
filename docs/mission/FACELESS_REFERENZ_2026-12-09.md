# Schnitt- und Tonanalyse · vertikaler Tech-Kurzfilm

Die Vorlage dauert 54,40 Sekunden. Das Bild ist 720 × 1280 bei 30 fps. Alle 1.628 Frames wurden dekodiert, mit 30 Bildern pro Sekunde auf Kontaktbögen betrachtet und über die RGB-Änderung zum Vorgängerframe gemessen. 15 besonders starke Bildänderungen wurden automatisch markiert. Dazu gehören Schnitte, Vollbildwechsel und einzelne starke Animationen. Die Audiodatei wurde vollständig mit FFmpeg vermessen und lokal mit Wortzeiten transkribiert. Eine direkte Hörwiedergabe stand im Analysetool nicht zur Verfügung.

[Messdaten pro Frame](faceless-reference-frames-2026-12-09.csv)

| Zeit | Bild und Funktion |
|---|---|
| 0,00–1,87 s | Themenversprechen und Sprecher sofort im Bild. Untertitel setzen ab Frame 2 ein. Die obere Produktleiste gibt dem Zuschauer sofort Kontext. |
| 1,87–7,13 s | Oben erscheint ein animiertes Konto- und Limit-Panel, später das Markenmotiv. Die Person unten hält den visuellen Zusammenhang. |
| 7,13–12,20 s | Eintritt in die Demo. Erst schwebende UI-Ansicht und Zoom, dann ab 9,57 s der erste Vollbild-Einschub mit ansteigender Zahl und Modellliste. |
| 12,20–22,27 s | Kurzer Zähler, danach erscheinen Modell-Symbole passend zur gesprochenen Aufzählung. Der Produktname wird am Ende als Text aufgebaut. |
| 22,27–26,33 s | Eine animierte Kurve füllt das Bild. Danach kurzer Reset auf die Person als Übergang zum eigentlichen Ablauf. |
| 26,33–32,10 s | Die Demo zeigt die Folge Limit → sichtbare Auswahl → Wechsel. Farbige Zustände bleiben lange genug stehen, um die Veränderung zu erkennen. |
| 32,10–35,13 s | Zweite zentrale Vollbild-Demo. Die Übergabe füllt sich Zeile für Zeile mit Stand, Entscheidung und nächsten Schritten. |
| 35,13–44,40 s | Rückkehr zur geteilten Ansicht. Die Folgeszene zeigt, wie das nächste Modell die Arbeit übernimmt und fortsetzt. |
| 44,40–54,27 s | Kurzer Nutzenabschluss, gefolgt von Guide und Handlungsaufforderung. Die letzten Screens bauen die Schritte nacheinander auf. |

Die klaren Untertitel wechseln fast durchgängig in kurzen Gruppen, häufig zwei bis vier Wörter in Versalien. Orange wandert mit der Betonung, Weiß hält die restliche Wortgruppe lesbar. Die drei auffälligsten Vollbild-Demos dauern zusammen rund 8,4 Sekunden. Im übrigen Film übernimmt der Creator viel der Bewegung durch Mimik, Gesten und wechselnde Ausschnittgröße. Eine konsequent gesichtslose Fassung braucht dafür animierte Zustandsänderungen, getrennte Detailansichten oder eigenes Bildschirmmaterial.

**Ton.** Das Transkript erfasste 203 Wörter, ungefähr 224 Wörter pro Minute einschließlich kurzer Pausen. Gemessen wurden −14,1 LUFS integriert, 2,5 LU Lautheitsumfang und −0,2 dBTP. Die Stimme bleibt dadurch sehr präsent. Ihre Betonungswechsel, die kurzen Pausen und die Bildanimation tragen den Rhythmus. Der fertige Stereomix erlaubt keine sichere Trennung von Musik, Effekten und Stimme. Behauptungen und Nutzungszahlen im Referenzvideo sind Aussagen des Clips und keine verifizierten Angaben.

## Umsetzung als Ein-Satz-Prompt im Studio

**9:16-Projekt → Crew → Faceless tech short → Produce video**.

> Erkläre in einem kurzen deutschen Faceless-Video, wie ein KI-Router bei einem Limit den Arbeitsstand ans nächste Modell übergibt.

| Rolle | Liefert |
|---|---|
| Writer | Einen direkten Einstieg, ein konkretes Beispiel und eine kurze Schlussfolgerung als getrennten Sprechertext. |
| Researcher | Begriffliche Leitplanken und Risiken für unbelegte Aussagen im Entwurf. |
| Cinematographer | Sechs bis acht geplante Grafikszenen mit Dauer, deutscher Überschrift und kurzen, sichtbaren Zuständen. |
| Sound | Einen lokalen Mix aus Sprecherstimme und zurückhaltendem synthetischem Klangbett. |
| Review | Prüft Skript und Shotplan. Technische Medienprüfung folgt separat nach dem Render. |
| Lokaler Export | Animiert die Grafiken, rendert das vertikale MP4 und brennt die wortweise hervorgehobenen Untertitel ein, wenn das lokale Whisper-Modell läuft. Die WebVTT-Datei ist zusätzlich verfügbar. |

Der Modus erzeugt eigene Grafiken und verwendet eine lokale Stimme. Die erste Fassung verwendet Kamerafahrten über Grafikszenen. Echte Bildschirmdemos, zustandsgesteuerte Einzelanimationen innerhalb jeder Einstellung und die Variabilität einer menschlichen Stimme sind weitere Qualitätsstufen.

## Live-Beispiel und geprüfte Abgabefassung

Der Ein-Satz-Lauf im sichtbaren Chrome-Studio erreichte den fertigen Export mit eingebrannten Untertiteln. Kilo und Pollinations lieferten vier Modellrollen. Sound nutzte den lokalen Audiopfad. Die Abgabefassung verwendet dieselben sieben Szenen mit korrigierter Schrift, neu erzeugtem Sprechertext und skriptgestützten Wort-Highlights. Sie dauert 38,93 Sekunden, misst 1080 × 1920 bei 30 fps und erreicht −16,42 LUFS bei −4,25 dBTP. Alle fünf technischen Qualitätsprüfungen waren grün.

- [Weiterarbeiten statt neu anfangen · MP4](../../artifacts/productions/weiterarbeiten.mp4) · [WebVTT](../../artifacts/productions/weiterarbeiten.vtt)
- [Live- und Exportnachweise](../../artifacts/productions/weiterarbeiten.evidence.json) · [Automatischer Lauf im Studio](faceless-tech-live-2026-12-09.png)
