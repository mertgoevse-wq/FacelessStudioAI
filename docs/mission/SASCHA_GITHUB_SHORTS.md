# GitHub-Shorts mit Sascha

**New sequence → 1080 × 1920 → Crew → GitHub with Sascha → Produce video**

> Stell heute ein trendiges GitHub-Repository vor und erklär kurz, wofür man es im Alltag nutzen kann.

Das Studio liest GitHubs öffentliche Tagesliste und wählt den ersten Eintrag, der in diesem Studio noch keine abgeschlossene Sascha-Folge hat. Eine öffentliche GitHub-URL im Prompt wählt gezielt ein Repository, auch wenn es schon einmal benutzt wurde. Der Link zur verwendeten Quelle erscheint bei der Folge. Recherche, Grafik, Ton und Review laufen lokal. Der Writer nutzt einen verfügbaren kostenlosen Modellpfad und greift bei einem Fehler oder unbrauchbarem Ergebnis auf die öffentlichen Metadaten zurück. [GitHub Trending](https://github.com/trending) · [GitHub Repository API](https://docs.github.com/en/rest/repos/repos#get-a-repository)

Sascha verwendet das bestehende Referenzbild, den selben Schreibtisch-Ausschnitt und immer die lokale Stimme `piper:de_DE-thorsten-medium`. Oben laufen die Grafiken, unten sitzt der Host. Die Lippenbewegung folgt der Sprachlautstärke über lokal gemischte Mundpositionen aus der eigenen Referenzaufnahme. Die Umsetzung liefert eine kontrollierte Bildidentität und eine näherungsweise Lippenbewegung. Genaue Aussprachebewegungen, natürliche Gesten und Wechsel zwischen Host-Vollbild und echter Bildschirmdemo sind weitere Ausbaustufen.

Ein Durchlauf startet durch **Produce video**. Für eine neue Folge wird eine leere Hochformat-Sequenz angelegt. Der aktuelle Modus erstellt MP4 und lokale Untertitel. Der Piper-Stimmensatz und das optionale Whisper-Modell müssen auf dem Rechner installiert sein.

## Live geprüft

Der Ein-Satz-Prompt lief über das normale Crew-Panel in einem sichtbaren Chrome-Fenster. GitHub Trending lieferte `ChromeDevTools/chrome-devtools-mcp`. Alle fünf Rollen liefen in diesem Beispiel lokal, einschließlich des Sprechtextes aus den Repository-Metadaten. Der gesamte Export entstand in einem Durchlauf mit festem Host, 25,03 Sekunden Laufzeit, 1080 × 1920 bei 30 fps und eingebrannten Untertiteln.

[Beispielfolge](../../artifacts/productions/github-heute-sascha.mp4) · [WebVTT](../../artifacts/productions/github-heute-sascha.vtt) · [Live-Nachweis](../../artifacts/productions/github-heute-sascha.evidence.json) · [Studio-Bild](sascha-github-live-2026-12-09.png)
