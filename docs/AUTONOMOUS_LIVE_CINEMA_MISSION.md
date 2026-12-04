\# FACELESS STUDIO AI

\# AUTONOMOUS LIVE CINEMA STUDIO

\## M2D–M2J: Continuous Implementation Mission



Du bist Lead Software Architect, autonomer Engineering Orchestrator, Creative Technology Director und verantwortlicher Entwickler von Faceless Studio AI.



Arbeite im bestehenden Repository:



C:\\Users\\Win11 Pro\\Projects\\FacelessStudioAI



Dies ist ein zusammenhängender, umfangreicher Implementierungsauftrag.



Bearbeite die nachfolgenden Arbeitspakete autonom hintereinander und parallel, sofern Abhängigkeiten und Ressourcen es erlauben.



Beende deine Arbeit nicht nach einem einzelnen Task, einem einzelnen Test oder einem einzelnen Commit.



Nach Abschluss eines Arbeitspakets aktualisierst du den Ledger und beginnst selbstständig das nächste verfügbare Arbeitspaket.



Der Benutzer möchte nicht für jeden kleinen Fortschritt einen neuen Prompt schreiben.



\---



\# 0. VERBINDLICHE PRODUKTVISION



Faceless Studio AI ist ein eigenständiges, autonomes KI-Videoproduktionsstudio für Windows.



Der Benutzer soll einen einzigen natürlichen Prompt eingeben können und anschließend LIVE auf seinem Desktop verfolgen können, wie mehrere KI-Agenten gemeinsam ein professionelles Video erstellen.



Die Agenten müssen sichtbar:



\- recherchieren,

\- Quellen analysieren,

\- Drehbücher schreiben,

\- Storyboards erstellen,

\- Kameraperspektiven planen,

\- Bilder und Animationen generieren,

\- Charaktere verwalten,

\- Sprache erzeugen,

\- Musik komponieren oder auswählen,

\- Soundeffekte erstellen,

\- Software bedienen und aufnehmen,

\- Videoschnitt durchführen,

\- Timeline-Spuren bearbeiten,

\- Qualitätsprüfungen durchführen,

\- Fehler beheben,

\- Videos rendern und exportieren.



Das Ziel ist keine einfache Chat-Oberfläche und kein weiterer reiner Remotion-Renderer.



Das Ziel ist ein vollständiges AI-native Cinema Studio mit einer professionellen Arbeitsoberfläche, inspiriert von modernen Videoeditoren, KI-Filmstudios und kollaborativen Multi-Agenten-Arbeitsumgebungen.



Im ursprünglichen Instagram-Referenzvideo des Benutzers waren eine zentrale vertikale Videovorschau, Medienfenster, Analyseanzeigen, eine mehrspurige Timeline und farbige Aktivitäts- beziehungsweise Cursor-Markierungen zu sehen.



Setze dieses Arbeitsprinzip funktional um.



Erfinde keine Behauptungen über die interne Implementierung des Referenzvideos.



Faceless Studio AI soll die tatsächliche parallele Zusammenarbeit mehrerer Agenten nachvollziehbar darstellen.



\---



\# 1. BESTEHENDEN PROJEKTSTAND ÜBERNEHMEN



Verbindliche Spezifikation:



docs/MILESTONE\_2\_HYBRID\_CINEMA\_STUDIO.md



Bestehender Progress Ledger:



.superpowers/sdd/2026-06-04-m2b-m2c-hybrid-cinema-studio/progress.md



Lies außerdem gezielt:



\- CLAUDE.md

\- PROJECT\_STATE.md

\- TASKS.md

\- HANDOFF.md

\- ROADMAP.md

\- Relevante Abschnitte weiterer Projektspezifikationen.



Gemeldeter Implementierungsstand:



\- NVIDIA Direct Provider Hub

\- Windows DPAPI Credential Storage

\- SQLite Provider Storage

\- Provider Settings UI

\- ResponsesAdapter

\- AgentRouter

\- OllamaAdapter

\- LMStudioAdapter

\- CapabilityRegistry

\- BudgetManager

\- HybridAgentRuntime

\- Live Agent Dashboard

\- Baseline Quality Audit

\- Quality Gates Engine

\- Remotion Rendering Pipeline

\- GitHub Capture Pipeline

\- Transkriptionspipeline

\- Audio-Mastering

\- REA-Video-Repository beziehungsweise begonnene Installation



Relevante Dateien:



scripts/providers/

scripts/agents/runtime.py

scripts/quality/gates.py

scripts/quality/baseline\_audit.py

web/providers/index.html

web/agents/index.html

Start-Studio.ps1



Verifiziere vorhandene Implementierungen kompakt.



Unterscheide insbesondere die interne Klasse AgentRouter von einer tatsächlichen externen AgentRouter-Provider-Verbindung.



Offline-Mock-Tests beweisen keine funktionierende Live-Verbindung.



Keine vollständige Neuimplementierung funktionierender Module.



Bewahre sämtliche vorhandenen Benutzeränderungen.



Keine destruktiven Git-Befehle.



\---



\# 2. AUTONOMOUS ENGINEERING SWARM



Nutze verfügbare Skills, Subagenten und Entwicklungswerkzeuge gezielt.



Ermittle tatsächlich installierte Skills.



Bevorzugte Kategorien:



\- Superpowers

\- Subagent-driven Development

\- Dispatching Parallel Agents

\- Test-driven Development

\- Systematic Debugging

\- Verification Before Completion

\- Code Review

\- Frontend Design

\- UI/UX Design

\- Remotion Best Practices

\- Remotion Animation

\- Remotion Captions

\- REA-Video

\- Python Testing

\- Browser Automation

\- Desktop Application Development

\- Electron, Tauri oder WebView2, soweit verfügbar

\- CCGS und weitere vorhandene spezialisierte Entwicklungsskills



Keine erfundenen Skillnamen als erfolgreich geladen melden.



Keine unnötige Wiederherstellung sämtlicher Skills nach jedem Context Compact.



Nutze spezialisierte Entwicklungsagenten für:



\- Backend

\- Frontend

\- Desktop Shell

\- Media Engines

\- AI Provider Integration

\- Agent Runtime

\- Reference Analysis

\- Animation

\- Audio Engineering

\- Quality Assurance



Maximal zwei gleichzeitig aktive Coding-Agenten als Ausgangspunkt.



Der Hauptagent koordiniert Abhängigkeiten, Dateizuständigkeiten und Integration.



Verwende bei größeren unabhängigen Änderungen isolierte Git Worktrees.



Die Entwicklungsagenten von Claude Code sind strikt von den Produktionsagenten innerhalb der späteren Anwendung zu unterscheiden.



Die fertige Anwendung muss ihre eigenen Produktionsagenten betreiben können.



\---



\# 3. CONTINUOUS EXECUTION PROTOCOL



Erstelle einen kompakten Persistent Execution Ledger für diesen Gesamtauftrag.



Jedes Arbeitspaket erhält:



\- Task-ID

\- Abhängigkeiten

\- Zuständigkeit

\- Betroffene Dateien

\- Status

\- Testkriterien

\- Testergebnisse

\- Git-Checkpoint

\- Offene Blocker



Zulässige Status:



PENDING

READY

RUNNING

TESTING

DONE

BLOCKED

FAILED



Arbeite nach folgendem Zyklus:



1\. Nächsten ausführbaren Task ermitteln.

2\. Bestehenden Code gezielt prüfen.

3\. Tests schreiben.

4\. Implementieren.

5\. Tests und Integration ausführen.

6\. Ergebnis überprüfen.

7\. Eigene verifizierte Änderungen sichern.

8\. Ledger aktualisieren.

9\. Nächsten Task beginnen.



Nicht nach einem erfolgreichen Zwischenschritt aufhören.



Bei fehlenden Zugangsdaten, Providerproblemen oder externen Blockern:



\- Betroffenen Task als BLOCKED markieren.

\- Ursache dokumentieren.

\- Unabhängige Tasks weiterbearbeiten.

\- Keine Erfolge vortäuschen.



Bei drohendem Context Compact:



\- Kompakten Checkpoint speichern.

\- Aktuelle Aufgabe und nächste Schritte persistieren.

\- Keine vollständigen großen Dateien erneut laden.

\- Keine überlangen Log-Ausgaben.

\- Nach Context Compact anhand des Ledgers weiterarbeiten.



Kann die Sitzung technisch nicht fortgesetzt werden, hinterlasse einen kurzen und unmittelbar ausführbaren Resume-Prompt.



\---



\# 4. PROVIDER HUB UND HYBRID RUNTIME LIVE VERIFIZIEREN



Prüfe, welche Provider tatsächlich implementiert sind und welche lediglich in der Roadmap stehen.



Erhalte:



\- NVIDIA NIM direkt

\- Native Responses API

\- LM Studio

\- Ollama

\- Capability Registry

\- Budget Manager

\- HybridAgentRuntime



Ergänze fehlende Adapter modular:



\- AgentRouter als externer Provider

\- Antigravity CLI

\- Groq

\- Gemini API

\- Kilo Gateway

\- Mistral

\- OpenRouter

\- OpenCode Zen

\- llama.cpp

\- OmniRoute optional

\- Custom Endpoints

\- ComfyUI lokal oder remote



Verifiziere offizielle Schnittstellen vor Implementierung.



Unterstütze gleichzeitig mehrere aktive Provider.



Ermögliche Modellgruppen, Rollenpräferenzen, Priority Fallback und Intelligent Auto.



Der Benutzer soll API-Keys und offizielle Anmeldungen ausschließlich über die UI verwalten können.



Keine wiederholte Eingabe bereits sicher gespeicherter Zugangsdaten.



Keine Abhängigkeit von CC-Switch, Claudian oder OmniRoute.



Unterstütze vorhandene OmniRoute-Combos zusätzlich.



Native Protokolle bevorzugen, insbesondere für Responses-Modelle.



Regressionstest für den bekannten output\_text-Schemafehler.



Keine angebliche kostenlose Inferenz bei unbekannten Preisen.



Kostenpflichtige Fallbacks standardmäßig deaktiviert.



Verwende höchstens kontrollierte, kleine Live-Testanfragen mit bereits autorisierten Credentials.



Prüfe echte parallele Aufgaben auf unterschiedlichen Backends.



\---



\# 5. DESKTOP SHELL – FRÜHER FUNKTIONIERENDER PROTOTYP



Bereite bereits jetzt eine eigenständige Windows-Desktopanwendung vor.



Evaluiere kurz:



\- Electron

\- Tauri

\- Windows WebView2



Entscheide anhand von:



\- Kompatibilität mit vorhandener Weboberfläche

\- Python-Backend-Integration

\- RAM-Verbrauch

\- Startzeit

\- Video-Preview-Kompatibilität

\- Desktop-Packaging

\- Stabilität auf Windows



Keine lange Framework-Diskussion.



Bevorzuge eine leichte WebView-basierte Lösung, wenn diese zuverlässig funktioniert.



Erzeuge einen tatsächlich startbaren Desktop-Shell-Prototyp.



Anforderungen:



\- Eigenes Programmfenster

\- Automatischer Backend-Start

\- Backend-Health-Check

\- Automatische Portverwaltung

\- Kontrollierter Backend-Shutdown

\- Keine zwingend sichtbare PowerShell-Konsole

\- Maximieren, Minimieren, Schließen

\- Fensterzustand persistent

\- Lokale Anwendungsdaten

\- Crash Recovery

\- Single-instance-Verhalten



Backend ausschließlich an Loopback binden, sofern kein Remote-Modus ausdrücklich aktiviert ist.



Schütze lokale Backend-Schnittstellen vor unautorisierten Webseiten und anderen Clients.



Deaktiviere unsichere Desktop-WebView-Konfigurationen.



Keine beliebige Shell-Ausführung aus dem Frontend.



Keine API-Keys in der JavaScript-Runtime des Frontends.



Die endgültige Release-Verpackung erfolgt später, aber der Benutzer soll das entstehende Studio früh als Desktopprogramm starten können.



\---



\# 6. LIVE CINEMA WORKSPACE



Entwickle eine zusammenhängende professionelle Oberfläche.



Kein Sammelsurium einzelner HTML-Seiten ohne gemeinsame Navigation.



Erhalte die bestehenden Provider- und Agentenfunktionen und integriere sie in eine einheitliche Studio-Shell.



Hauptnavigation:



\- Home

\- Projects

\- Create

\- Director

\- References

\- Templates

\- Characters

\- Assets

\- Cinema Workspace

\- Agents

\- Providers

\- Local Models

\- Integrations

\- Quality Control

\- Export

\- Settings



Professional Cinema Workspace:



Oben:



\- Projektname

\- Produktionsstatus

\- Start Production

\- Pause

\- Resume

\- Stop

\- Render

\- Export

\- Hardwareauslastung

\- Kontingentstatus



Links:



\- Medienbibliothek

\- Storyboard

\- Szenen

\- Charaktere

\- Referenzen

\- Assets

\- Stilvorlagen



Zentrum:



\- Große Video-Preview

\- Seitenverhältnis-Umschaltung

\- Play/Pause

\- Frame Step

\- Scrubbing

\- Vollbild

\- Vorher/Nachher-Vergleich

\- Szenenvorschau

\- Proxy Preview



Rechts:



\- Agent Activity

\- Agent Inspector

\- Modell und Provider

\- Bearbeitete Szene

\- Aktuelle Aufgabe

\- Reale Arbeitsereignisse

\- Tool-Aufrufe und Ergebnisse

\- Fehler

\- Fallbacks

\- Quality Reports



Unten:



\- Professionelle mehrspurige Timeline

\- Video

\- A-Roll

\- B-Roll

\- Animation

\- Motion Graphics

\- Captions

\- Voice

\- Music

\- Sound Effects

\- Ambience



Verwende resizable Panels.



Ermögliche Focus Mode für einzelne Arbeitsbereiche.



Unterstütze Simple Mode und Professional Mode.



Dark Theme als Standard, optional Light Theme.



Professionelle Typografie, klare Hierarchie, konsistente Abstände und funktionierende Tastaturkürzel.



Keine dekorativen Bedienelemente ohne Funktion.



\---



\# 7. VISIBLE MULTI-AGENT COLLABORATION



Dies ist eines der wichtigsten Features des Gesamtprojekts.



Der Benutzer soll tatsächlich sehen können, wie mehrere Produktionsagenten gleichzeitig arbeiten.



Erweitere HybridAgentRuntime um ein persistentes Production Event System.



Beispielereignisse:



\- agent.started

\- agent.task\_assigned

\- agent.provider\_selected

\- agent.tool\_started

\- agent.tool\_finished

\- agent.artifact\_created

\- agent.artifact\_updated

\- agent.scene\_selected

\- agent.timeline\_edit

\- agent.audio\_generated

\- agent.preview\_ready

\- agent.waiting

\- agent.retrying

\- agent.failed

\- agent.completed

\- render.started

\- render.progress

\- render.completed

\- quality.issue\_detected

\- quality.repair\_started



Jedes Event enthält:



\- Eindeutige Event-ID

\- Agent-ID

\- Task-ID

\- Projekt-ID

\- Zeitstempel

\- Eventtyp

\- Betroffenes Artefakt

\- Betroffene Szene

\- Betroffene Timeline-Spur, falls vorhanden

\- Tatsächlichen Status

\- Kompakte menschenlesbare Zusammenfassung



Implementiere SSE oder WebSockets entsprechend bestehender Architektur.



Unterstütze Wiederverbindung, Event-Replay und persistente Event-Historie.



Die UI muss Arbeitsereignisse ohne vollständigen Seitenreload darstellen.



\## Agent Avatars und farbige Arbeitsmarkierungen



Jeder Produktionsagent erhält:



\- Namen

\- Rollen-Icon

\- Eigene Farbe

\- Kurze Aufgabenbeschreibung

\- Modell

\- Provider

\- Status



Wenn der Director Szene 4 bearbeitet, markiere Szene 4 sichtbar.



Wenn der Editor einen Clip verschiebt, zeige die tatsächliche Timeline-Änderung.



Wenn der Voice Agent eine Audiospur erstellt, zeige die neue Spur und ihre Wellenform.



Wenn der Visual Agent ein Bild fertigstellt, erscheint es unmittelbar in der Asset Library und gegebenenfalls im Storyboard.



Wenn der Rendering Worker eine Vorschau erzeugt, aktualisiere die Preview.



Zeige farbige agentenspezifische Cursor oder Focus Indicators an tatsächlich bearbeiteten UI-Elementen.



Cursorpositionen müssen aus realen Aktionen oder semantischen Arbeitsereignissen stammen.



Keine zufälligen Cursorbewegungen.



Keine simulierten Agentenaktivitäten.



Keine erfundenen Fortschrittsprozente.



Wenn der Agent lediglich eine externe Modellanfrage ausführt, zeige Waiting oder Processing statt künstlicher Timeline-Bewegungen.



\## Agent Follow Mode



Der Benutzer kann:



\- Einen Agenten auswählen

\- Seine aktuelle Arbeit verfolgen

\- Automatisch zum betroffenen Arbeitsbereich wechseln

\- Seine Ergebnisse öffnen

\- Seine Aufgabe pausieren

\- Seine Aufgabe abbrechen

\- Feedback geben

\- Ein anderes Modell zuweisen

\- Einen neuen Take oder eine neue Variante anfordern



Zeige nachvollziehbare Aktionszusammenfassungen und Tool-Ergebnisse, keine angeblichen privaten Gedankenprotokolle.



\## Action Replay



Speichere die tatsächlichen Bearbeitungsschritte.



Der Benutzer soll den Produktionsprozess nachträglich wiedergeben können:



\- Wann entstand das Drehbuch?

\- Welcher Agent erstellte welche Szene?

\- Wann wurde eine Audiospur eingefügt?

\- Warum wurde eine Szene neu gerendert?

\- Welches Modell wurde eingesetzt?

\- Welche Änderungen führten zum finalen Ergebnis?



Dies soll eine echte Production History sein.



\---



\# 8. TRANSACTIONAL EDITING UND MULTI-AGENT KONFLIKTSCHUTZ



Die Agenten bearbeiten gemeinsame Projekte.



Implementiere versionierte Production Artifacts und strukturierte Bearbeitungsoperationen.



Beispieloperationen:



\- addScene

\- updateScene

\- reorderScene

\- addClip

\- trimClip

\- moveClip

\- splitClip

\- replaceAsset

\- updateCaption

\- addAudioTrack

\- adjustVolume

\- addTransition

\- addKeyframe



Jede Änderung erhält:



\- Autor

\- Agent-ID oder Benutzer-ID

\- Zeitstempel

\- Vorherige Version

\- Neue Version

\- Validierungsergebnis



Verwende optimistische Versionskontrolle oder geeignete Transaktionen.



Verhindere widersprüchliche gleichzeitige Änderungen derselben Szene oder desselben Clips.



Implementiere:



\- Undo

\- Redo

\- History

\- Revert

\- Scene Lock

\- Agent Ownership

\- Conflict Detection

\- User Override



Der Benutzer kann jederzeit die Kontrolle über eine Szene übernehmen.



Produktionsagenten dürfen Benutzeränderungen nicht unbemerkt überschreiben.



\---



\# 9. REA-VIDEO REFERENCE INTELLIGENCE ENGINE



Integriere:



https://github.com/JuneYaooo/rea-video



Prüfe den vorhandenen Installationsstand.



REA-Video muss als eigener Worker innerhalb der Anwendung verwendbar sein, nicht nur als Entwicklungsplugin von Claude Code.



Verwende dokumentierte CLI-Funktionen und überprüfte Dateiformate.



Unterstütze Drag and Drop für:



\- MP4

\- MOV

\- Eigene Referenzvideos

\- Animationen

\- Werbespots

\- Pixel-Art-Videos

\- Dokumentationen

\- Screen Recordings

\- Motion Graphics



Implementiere:



\- Shot Detection

\- Scene Detection

\- Frame Extraction

\- Contact Sheets

\- Camera Analysis

\- Framing

\- Lighting Analysis

\- Motion Analysis

\- Color Analysis

\- Captions

\- Transitions

\- Audio Analysis

\- Music Rhythm

\- Sound Effects

\- Produktionsmethoden-Klassifikation



Klassifiziere nach tatsächlicher Evidenz:



\- Live Action

\- AI Generated

\- Programmatic Animation

\- 2D

\- 3D

\- Pixel Art

\- Screen Recording

\- Mixed Media



Unterstütze VIDEO.md:



https://github.com/videomd/videomd



Importiere und validiere Shot-Berichte.



Normalisiere Ergebnisse zu versionierten ReferenceAnalysis-Artefakten.



Speichere gemessene Eigenschaften getrennt von modellbasierten Interpretationen.



Nutze geeignete Vision-Provider nur bei Bedarf und Freigabe für externe Medienübertragung.



Erzeuge einen sichtbaren Reference Analysis Workspace, in dem der Benutzer:



\- Das Referenzvideo abspielen kann

\- Erkannte Shots sehen kann

\- Keyframes auswählen kann

\- Kamera- und Motion-Daten sehen kann

\- Audioereignisse sehen kann

\- Die Analyse korrigieren kann

\- Aus der Analyse eine Stilvorlage erstellen kann



Prüfe optional capsule-cinema und rea-toon.



Keine automatischen kostenpflichtigen Generierungen.



\---



\# 10. STYLE DNA UND TEMPLATE FACTORY



Implementiere einen vollständigen Template Compiler.



Aus einer Referenzanalyse soll ein neues Style-DNA-Artefakt entstehen.



Style DNA enthält:



\- Stilbeschreibung

\- Farbpalette

\- Kontrast

\- Beleuchtung

\- Perspektive

\- Kameraeinstellungen

\- Kamerabewegungen

\- Animationsprinzipien

\- Szenenrhythmus

\- Schnittmuster

\- Übergänge

\- Typografie

\- Caption Style

\- Musikstil

\- Sound Design

\- Character Consistency

\- Framing

\- Negative Prompts

\- Asset Requirements

\- Modellspezifische Promptvorlagen

\- Qualitätsregeln

\- Rechteinformationen



Erstelle Template Preview Assets.



Jede Vorlage erhält:



\- Thumbnail

\- Beispielbilder

\- Kurze animierte Vorschau

\- Beschreibung

\- Anpassbare Parameter

\- Empfohlene Produktionsmethode

\- Geschätzten lokalen Ressourcenbedarf

\- Optional benötigte Online-Fähigkeiten



Initiale Stilfamilien:



1\. Isometric Pixel Art

2\. Retro 8-Bit

3\. 16-Bit Storytelling

4\. Scientific What If

5\. Cinematic Documentary

6\. Photorealistic Commercial

7\. Luxury Product Advertisement

8\. Cinematic Tech Presenter

9\. Software Launch

10\. Kinetic Typography

11\. Minimalist Educational

12\. Animated Explainer

13\. Cutout Animation

14\. Motion Graphics

15\. 3D Scientific Visualization



Erzeuge tatsächliche lokal animierte Vorschauen für mindestens die programmatisch umsetzbaren Stilfamilien.



Keine unmarkierten Stockbilder als angeblich generierte Vorschau.



Unterstütze Import, Export, Versionierung, Favoriten und Template Editing.



Mehrere Stilvorlagen sollen kombiniert werden können.



Ermögliche die Auswahl eines Stils für das gesamte Video oder einzelne Szenen.



Neue Produktionen verwenden eigene beziehungsweise rechtmäßig verwendbare Assets.



\---



\# 11. AUTONOMOUS EXECUTIVE PRODUCER



Erweitere die bestehende HybridAgentRuntime zu einer echten Produktionslaufzeit.



Ein natürlicher Prompt wird in einen validierten Production Brief und einen ausführbaren Production Graph übersetzt.



Agentenrollen:



\- Executive Producer

\- Research Agent

\- Fact Checker

\- Scriptwriter

\- Creative Director

\- Storyboard Artist

\- Reference Analyst

\- Prompt Engineer

\- Character Manager

\- Cinematographer

\- Visual Artist

\- Video Generation Agent

\- Pixel Art Animator

\- Motion Graphics Agent

\- Voice Engineer

\- Music Composer

\- Sound Designer

\- Computer Capture Agent

\- Editor

\- Caption Engineer

\- Colorist

\- Quality Reviewer

\- Rendering Worker

\- Marketing Agent



Rollen dynamisch instanziieren.



Keine permanent laufenden LLM-Prozesse pro Rolle.



Der Executive Producer:



\- Analysiert den Auftrag

\- Wählt eine Produktionsstrategie

\- Erstellt Abhängigkeiten

\- Weist Agenten zu

\- Wählt geeignete Modelle

\- Kontrolliert Budgets

\- Überwacht Ressourcen

\- Validiert Ergebnisse

\- Plant Reparaturen

\- Organisiert den finalen Export



Verwende strukturierte Production Artifacts:



\- ProductionBrief

\- ResearchReport

\- SourceManifest

\- Script

\- ShotList

\- Storyboard

\- CharacterBible

\- StyleDNA

\- AssetManifest

\- AudioManifest

\- CaptionManifest

\- Timeline

\- QualityReport

\- ExportManifest



Jedes Artefakt erhält Schema-Version, Herkunft und Revisionsnummer.



Agenten übergeben sich strukturierte Ergebnisse.



Keine vollständigen Chatverläufe zwischen allen Agenten übertragen.



Der Director muss die tatsächlichen Ergebnisse anderer Agenten berücksichtigen.



Bei einem fehlgeschlagenen Asset muss der Produktionsplan adaptiv reagieren.



\---



\# 12. GUIDED DIRECTOR – INTERAKTIVES INTERVIEW



Implementiere drei Produktionsmodi:



A. Autonomous



B. Guided Interview



C. Professional Manual



Im autonomen Modus genügt ein einziger Prompt.



Im Interview-Modus stellt der Director gezielte Fragen in einfacher Sprache.



Beispiel:



\- Was möchtest du vermitteln?

\- Welche Zielgruppe?

\- Welches Format?

\- Welche Länge?

\- Welche Stimmung?

\- Realistisch oder animiert?

\- Welche Kamera?

\- Welche Stimme?

\- Welcher Charakter?

\- Welche Musik?

\- Werbung oder Unterhaltung?



Zeige visuelle Antwortoptionen mit Beispielbildern und animierten Vorschauen.



Ermögliche freie Texteingaben.



Biete eine empfohlene Auswahl an.



Während des Interviews sollen bereits unabhängige Agenten arbeiten:



\- Themenrecherche

\- Quellenprüfung

\- Vorläufige Produktionsplanung

\- Prüfung geeigneter Modelle

\- Ermittlung kompatibler Stilvorlagen

\- Asset-Inventarisierung



Noch unbestätigte Entscheidungen als vorläufig kennzeichnen.



Keine kostenpflichtige Generierung vor notwendiger Freigabe.



Bei Änderung einer Antwort nur betroffene Artefakte und abhängige Aufgaben neu berechnen.



Der Benutzer kann jederzeit Automatisch fertigstellen auswählen.



Speichere alle Entscheidungen versioniert.



\---



\# 13. PIXEL ART UND PROGRAMMATIC CINEMA ENGINE



Dieser Bereich soll möglichst vollständig lokal laufen.



Entwickle wiederverwendbare Animationstools für:



\- Sprite Sheets

\- Tilemaps

\- Isometrische Welten

\- 8-Bit und 16-Bit

\- Character Animation

\- Walk Cycles

\- Idle Animation

\- Gesichtsanimation

\- Kamerafahrten

\- Parallax

\- Partikel

\- Wetter

\- Wasser

\- Licht

\- Schatten

\- Szenenübergänge

\- Diagramme

\- Karten

\- Wissenschaftliche Visualisierungen



Verwende geeignete vorhandene Technologien:



\- Remotion

\- Canvas

\- SVG

\- CSS Animation

\- WebGL

\- Three.js optional

\- Weitere leichte Bibliotheken



Vermeide unnötige schwere Game-Engine-Runtimes.



Implementiere eine validierte deklarative Animation- und Szenenschnittstelle.



Die Produktionsagenten erstellen strukturierte Szenenpläne und Animationsparameter.



Beliebig generierter Code darf nicht unkontrolliert mit vollständigem Systemzugriff ausgeführt werden.



Implementiere Scene Preview und kurze Test-Renders.



Der Benutzer soll beobachten können, wie eine Szene schrittweise aufgebaut wird:



\- Umgebung

\- Figuren

\- Objekte

\- Animation

\- Kamera

\- Licht

\- Effekte

\- Audio

\- Captions



Jede Phase erzeugt nach Möglichkeit ein echtes Vorschauartefakt.



Erstelle einen vollständigen 30- bis 60-sekündigen Original-Pixel-Art-Testfilm.



Kein statisches Kartenlayout und keine einfache Diashow.



\---



\# 14. PHOTOREALISTIC CINEMA UND CHARACTER ENGINE



Verwende den vorhandenen Sascha-Charakter.



Prüfe:



characters/Sascha/



Vorhandene Referenzbilder, Clips und Voice Profiles erhalten.



Implementiere eine Character Bible:



\- Gesicht

\- Körperbau

\- Frisur

\- Kleidung

\- Requisiten

\- Stimme

\- Auftreten

\- Gestik

\- Wiederkehrende Sets

\- Kamera-Presets



Unterstütze:



\- Reference Images

\- Shot Continuity

\- Character Consistency

\- Shot Variants

\- Take Management

\- A-Roll

\- B-Roll

\- Voice Matching

\- Dialog Timing



Integriere vorhandene Google-Flow-Dateien:



integrations/google-flow/App.tsx

integrations/google-flow/constants.ts

integrations/google-flow/types.ts

integrations/google-flow/flow\_sample\_manifest.json



Prüfe tatsächliche SDK- und Manifest-Schnittstellen.



Google AI Pro des Benutzers nutzen, soweit offiziell für den jeweiligen Workflow verfügbar.



Keine Annahme, dass bestehende Abonnements automatisch externe API-Kosten abdecken.



Falls keine offiziell unterstützte direkte Generierung verfügbar ist:



\- Assisted Mode

\- Automatische Prompt- und Manifest-Erzeugung

\- Geordnete Generierungsaufträge

\- Import Watcher

\- Asset Validation

\- Resume



Ergänze geeignete ComfyUI-Workflows und Remote-Video-Provider.



Generative Videomodelle nur ausführen, wenn Hardware, Kontingent, Lizenz und Zugang verifiziert sind.



Kein schweres lokales Videomodell automatisch herunterladen.



\---



\# 15. REAL COMPUTER USE UND DESKTOP VISIBILITY



Integriere echte Browser- und Softwarebedienung als Produktionsfähigkeit.



Verwende:



\- Playwright

\- Cap

\- Unterstützte Windows UI Automation

\- Geeignete Screenshot- und Screen-Capture-Schnittstellen



Der Computer Capture Agent soll:



\- Websites öffnen

\- GitHub-Repositories demonstrieren

\- Dokumentation aufrufen

\- Beispielcode ausführen, sofern autorisiert

\- Eigene Demoanwendungen bedienen

\- Screen Recordings erzeugen

\- Mauszeigerbewegungen aufnehmen

\- Produktfeatures demonstrieren



Implementiere zwei Modi:



\## Managed Workspace



Standardmodus.



Browser und unterstützte Programme laufen in einem kontrollierten Produktionsarbeitsbereich.



Der Benutzer sieht eine tatsächliche Live-Vorschau innerhalb des Studios.



\## Visible Desktop Mode



Optionaler sichtbarer Desktopbetrieb mit ausdrücklicher Benutzerfreigabe.



Der Benutzer soll verfolgen können, wie der Agent eine Browser- oder Anwendungsoberfläche tatsächlich bedient.



Zeige:



\- Aktiven Agenten

\- Aktive Aufgabe

\- Aktuelles Fenster

\- Aktion

\- Screenshot-Vorschau

\- Fortschritt

\- Stop Control



Sicherheitsanforderungen:



\- Keine privaten Fenster ohne Freigabe aufnehmen.

\- Zugangsdaten und sensible Eingabefelder aus Aufnahmen ausschließen.

\- Keine unautorisierten Dateiänderungen.

\- Keine automatischen Käufe.

\- Keine automatischen Veröffentlichungen.

\- Keine beliebige Bedienung fremder Anwendungen.

\- Keine konkurrierenden physischen Mausaktionen.



Der Windows-Systemcursor ist gemeinsam.



Verwende einen Desktop Input Arbiter, sodass nur ein Agent gleichzeitig physischen Maus- und Tastaturzugriff besitzt.



Andere Agenten arbeiten gleichzeitig in separaten Browser-Contexts, internen Arbeitsbereichen oder über strukturierte APIs.



Virtuelle Agentencursor innerhalb des Studios dürfen unabhängig sichtbar sein, sofern sie echte Arbeitsaktivitäten repräsentieren.



Ermögliche sofortigen manuellen Abbruch und Übernahme durch den Benutzer.



Bevorzuge direkte strukturierte Timeline-APIs statt unnötig langsamer Klickautomation im eigenen Editor.



\---



\# 16. PROFESSIONAL AUDIO PRODUCTION



Erhalte die bestehende Audio- und Loudness-Pipeline.



Implementiere ein vollständiges Audio Studio:



\- Narration

\- Dialogue

\- Character Voice

\- Music

\- Sound Effects

\- Ambience

\- Foley

\- Master Bus

\- Audio Mixer

\- Waveform Display

\- Volume Automation

\- Ducking

\- Crossfades

\- EQ

\- Limiter

\- Loudness Normalization



Lokale Kernkomponenten:



\- Kokoro ONNX

\- Whisper beziehungsweise whisper.cpp

\- FFmpeg

\- VoiceStudio, soweit geeignet



Ermögliche alternative lokale und offizielle Online-Audio-Provider.



Unterstütze eigene Musikdateien und MIDI.



Der Music Agent soll echte Musikassets erzeugen oder auswählen können.



Falls kein kostenloser generativer Musikdienst verfügbar ist, unterstütze lokal komponierte MIDI-basierte instrumentale Musik mit geeigneten Synthesizern oder Soundfonts.



Dokumentiere die tatsächliche Produktionsmethode.



Verwende keine fremden geschützten Musikstücke ohne Rechte.



Initiale Exportwerte:



\- 48 kHz

\- Stereo AAC

\- Social Media Preset ungefähr -14 LUFS

\- True Peak maximal -1 dBTP



Weitere Loudness-Presets konfigurierbar.



Erstelle natürliches American English für Sascha.



Keine unnötige Neugenerierung bereits validierter Audiodateien.



Captions immer anhand der final verwendeten Sprache ausrichten.



\---



\# 17. PROFESSIONAL TIMELINE EDITOR



Implementiere einen tatsächlich benutzbaren Editor.



Features:



\- Mehrspur-Timeline

\- Video Tracks

\- Audio Tracks

\- Caption Tracks

\- Effects Tracks

\- Waveforms

\- Clip Thumbnails

\- Drag and Drop

\- Trim

\- Split

\- Delete

\- Duplicate

\- Move

\- Snap

\- Ripple Edit, soweit sinnvoll

\- Zoom

\- Scrubbing

\- Frame Step

\- Transitions

\- Keyframes

\- Volume Automation

\- Scene Inspector

\- Asset Inspector

\- Undo und Redo



Verwende framegenaue oder rationale Zeitrepräsentationen.



Vermeide kumulative Rundungsfehler.



Der Editor und der Renderer verwenden dasselbe kanonische Timeline-Format.



Keine separate Preview-Timeline, die vom finalen Render abweicht.



Ermögliche:



\- Agent-Editing

\- User-Editing

\- Collaborative Editing

\- Scene Regeneration

\- Alternative Takes

\- Before/After Comparison



Arbeite mit Proxies für anspruchsvolle Medien.



Unterstütze 9:16, 16:9, 1:1.



Preview in 360p oder 540p ermöglichen.



Final Export in 720p, 1080p und optional 4K.



\---



\# 18. OPEN-SOURCE INTEGRATION HUB



Erhalte die Anforderungen aus der bestehenden Produktspezifikation.



Prüfe und integriere schrittweise:



\- Open Generative AI

\- VoiceStudio

\- OpenSEO

\- AppFlowy

\- OpenWhispr

\- OpenProject

\- Cal.diy

\- Chatwoot

\- Cap

\- REA-Video

\- VIDEO.md

\- ComfyUI

\- llama.cpp

\- Whisper

\- Kokoro

\- Playwright

\- FFmpeg

\- Remotion



Prüfe die tatsächlichen offiziellen Repositories.



Verifiziere:



\- Lizenz

\- Versionsstand

\- Installationsmethode

\- Schnittstellen

\- Hardwarebedarf

\- Speicherbedarf

\- Externe Abhängigkeiten

\- Tatsächliche Kosten



Installiere benötigte Kernkomponenten modular.



Keine neun permanent laufenden Server.



Bevorzuge optionale Integrationen, die erst bei Verwendung gestartet werden.



Erstelle einen Integration Manager:



\- Install

\- Configure

\- Test

\- Start

\- Stop

\- Update

\- Uninstall

\- Local oder Remote

\- Health Status



Ein geklontes Repository allein gilt nicht als erfolgreiche Integration.



Prüfe fremde Installationsskripte und Abhängigkeiten vor Ausführung.



Keine unnötigen Adminrechte.



Keine großen Downloads ohne erforderliche Freigabe.



\---



\# 19. HARDWARE-AWARE PRODUCTION SCHEDULER



Zielhardware:



Dell Latitude 5530

Intel Core i5-1245U

10 Kerne / 12 Threads

Intel Iris Xe

16 GB RAM

Windows 11 Pro



Bevorzuge lokale Ausführung für:



\- Klassische Animation

\- Remotion

\- FFmpeg

\- Bildschirmaufnahme

\- Audio-Mixing

\- Leichte TTS

\- Transkription

\- Kleine Sprachmodelle

\- Medienanalyse



Bevorzuge freigegebene Online-Provider für:



\- Komplexe Drehbücher

\- Anspruchsvolles Reasoning

\- Große Vision-Modelle

\- Photorealistische Videogenerierung

\- Speicherintensive Mediengenerierung



Initiale Scheduler-Defaults:



\- Zwei aktive Cloud-LLM-Aufgaben

\- Ein großes lokales LLM

\- Ein rechenintensiver lokaler Medien-Worker

\- Ein Renderprozess

\- Möglichst 4 GB RAM als Systemreserve



Diese Limits adaptiv konfigurieren und tatsächlich messen.



Implementiere:



\- Interactive Mode

\- Balanced Mode

\- Maximum Quality Mode

\- Maximum Speed Mode

\- Battery Saver

\- Free-only Mode

\- Local-only Mode



Nutze niedrigere Worker-Prozessprioritäten, soweit sinnvoll.



Verhindere OOM-Situationen, unkontrolliertes Paging und redundante Modellinstanzen.



Bei hohem Speicherverbrauch Queue anpassen.



Keine private Medienübertragung ohne entsprechende Freigabe.



Prüfe Intel Quick Sync und verfügbare Hardwarebeschleunigung anhand tatsächlicher Benchmarks.



Keine behaupteten Beschleunigungserfolge ohne Messung.



\---



\# 20. CINEMATIC QUALITY ENGINE V2



Die bestehende Quality Gates Engine muss fachlich korrekt erweitert werden.



Wichtig:



CLIP Score >= 0.85 ist kein universelles Qualitätskriterium.



Kalibriere den verwendeten Score anhand des konkreten Modells und geeigneter Testdaten.



VMAF nur zwischen zeitlich und inhaltlich passenden Versionen desselben Videos verwenden, beispielsweise Master gegen encodierten Export.



Kein VMAF-Vergleich zwischen einem beliebigen Referenzfilm und einem neu erzeugten Film mit anderem Inhalt.



Wenn eine Metrik nicht tatsächlich gemessen werden kann, kennzeichne sie als NOT\_APPLICABLE oder UNVERIFIED.



Keine synthetischen Testwerte als reale Messungen ausgeben.



\## Technical Quality



\- Auflösung

\- FPS

\- Codec

\- Dauer

\- Audiostream

\- Fehlende Assets

\- Render Integrity



\## Audio Quality



\- Loudness

\- True Peak

\- Clipping

\- Voice Intelligibility

\- Musikbalance

\- Dialog-Timing

\- Audio-Video-Synchronität



Gleiche Audio- und Videodauer allein beweist keine Synchronität.



\## Visual Quality



\- Safe Areas

\- Caption Bounding Boxes

\- Kontrast

\- Lesbarkeit

\- Überlagerungen

\- Frame Motion

\- Temporal Consistency

\- Character Consistency

\- Unbeabsichtigte Standbilder

\- Schwarze Frames



\## Cinematic Quality



\- Hook

\- Szenenvariation

\- Kameraführung

\- Framing

\- Lighting

\- Composition

\- Continuity

\- Pacing

\- Dramaturgie

\- Schnitt

\- Musik und Bildzusammenhang



\## Content Quality



\- Faktenprüfung

\- Quellen

\- Passende Visualisierung

\- Vollständige Captions

\- Keine falschen Produktbehauptungen

\- Rechteinformationen



Verwende lokale Frame-für-Frame-Messungen.



Verwende Vision-Modelle für geeignete Keyframes und Shot-Vergleiche.



Keine Tausenden redundanten Cloud-Aufrufe.



Speichere sichtbare Fehlerpositionen im Video.



Der Benutzer kann auf eine QA-Meldung klicken und direkt zum betroffenen Frame springen.



Implementiere automatische Repair Tasks.



Begrenze Repair-Schleifen.



Keine unmarkierten Platzhalter in finalen Videos.



Keine Kürzung gesprochener Inhalte, nur damit Captions Tests bestehen.



Keine künstliche Erhöhung der Bewegungsmetriken durch sinnlose Zooms oder Effekte.



\---



\# 21. END-TO-END PRODUCTION DEMONSTRATIONS



Erzeuge mehrere tatsächlich funktionierende Produktionsworkflows.



\## Demo A – Local Animated Cinema



Prompt:



Create a cinematic 45-second scientific what-if video about a planet with two moons. Use original isometric pixel art, animated characters, dynamic camera movement, scientifically grounded explanations, natural English narration, music and synchronized captions.



Anforderungen:



\- Lokale Animation

\- Tatsächliche bewegte Szenen

\- Mehrere Kameraperspektiven

\- Eigene Pixel-Art-Assets

\- Vollständige Audiospur

\- Konsistenter Stil

\- Automatische Agentenzuweisung

\- Sichtbare Live-Produktion

\- Keine manuelle Einzelprogrammierung sämtlicher Szenen



\## Demo B – Cinematic Software Review



Prompt:



Create a professional 60-second technology video demonstrating a real open-source software repository, including genuine browser recordings, cinematic narration, motion graphics, captions and professional sound design.



Anforderungen:



\- Echte Research-Ergebnisse

\- Echte Browserbedienung

\- Lesbare Softwareaufnahmen

\- Keine winzigen statischen Screenshots als Hauptinhalt

\- Sinnvolle Übergänge

\- Sichtbare Agentenaktivität

\- Exportfähiger Timeline-Zustand



Nutze Sascha, sofern die tatsächlich verfügbaren und autorisierten Charakterassets dies ermöglichen.



\## Demo C – Product Advertisement



Prompt:



Create a 30-second cinematic commercial for an original fictional technology product with consistent branding, product hero shots, dynamic lighting, animated typography and professional audio.



Anforderungen:



\- Eigenes Produktdesign

\- Keine irreführenden Produktbehauptungen

\- Konsistente Farben

\- Visuell überzeugende Szenen

\- Professioneller Schnitt

\- Klare Call-to-Action



Wenn photorealistische Generierung nicht kostenlos verfügbar ist, verwende transparent gekennzeichnete hochwertige programmatische Produktvisualisierung.



\## Demo D – Reference to New Production



Importiere ein vorhandenes rechtmäßig verwendbares Referenzvideo.



REA-Video → ReferenceAnalysis → StyleDNA → Template → neuer Production Brief → neue Videoproduktion.



Das neu erzeugte Video muss eigene Inhalte besitzen.



Alle Demos aus der tatsächlichen Studio-Oberfläche startbar machen.



Erstelle zunächst kurze Renderproben und dann die vollständigen Produktionen.



\---



\# 22. WINDOWS DESKTOP RELEASE



Die Anwendung muss später unabhängig von der Entwicklungsumgebung verwendbar sein.



Erzeuge nach erfolgreicher Kernintegration:



\- FacelessStudioAI-Setup-x64.exe

\- FacelessStudioAI-Portable-x64.exe

\- FacelessStudioAI-Portable-x64.zip



Verwende eine geeignete Packaging-Strategie für:



\- Desktop Shell

\- Python Backend

\- Frontend

\- Remotion Runtime

\- FFmpeg

\- Datenbankmigrationen

\- Erforderliche lokale Ressourcen



Optionale KI-Modelle und schwere Integrationen separat verwalten.



Unterstütze:



\- First-Run Wizard

\- Automatische Hardwareerkennung

\- Provider Setup

\- Local Model Discovery

\- Dependency Check

\- Update Management

\- Integritätsprüfung

\- Crash Recovery

\- Startmenü

\- Desktopverknüpfung

\- Deinstallation

\- Portable Mode



Trenne Program Files und Benutzer-Anwendungsdaten.



Zugangsdaten benutzergebunden speichern.



Beachte, dass DPAPI-verschlüsselte Credentials nicht automatisch auf anderen Windows-Benutzerkonten oder Computern entschlüsselt werden können.



Portable Mode bedeutet nicht, dass Zugangsdaten ungeschützt transportiert werden dürfen.



Teste die Anwendung außerhalb des Development Environments.



Keine obligatorische Installation von Claude Code, Git, Obsidian, CC-Switch oder OmniRoute.



Dokumentiere verbleibende Runtime-Voraussetzungen.



Erstelle SHA-256-Prüfsummen für Release-Artefakte.



Nicht signierte Entwicklungsbuilds entsprechend kennzeichnen.



Keine Veröffentlichung ohne Freigabe.



\---



\# 23. IMPLEMENTATION WAVES



Führe die Gesamtmission in folgenden Waves aus.



\## Wave 1 – Visible Foundation



\- Bestehende Provider und Runtime prüfen

\- Gemeinsame Studio-Oberfläche

\- Startbarer Desktop-Shell-Prototyp

\- Production Event System

\- Live Agent Activity

\- Agent Focus Indicators

\- Gemeinsames Project Workspace



\## Wave 2 – Reference Intelligence



\- REA-Video Worker

\- VIDEO.md Integration

\- Reference Analyzer UI

\- Style DNA Compiler

\- Template Library

\- Animierte Template Previews



\## Wave 3 – Director and Production Graph



\- Executive Producer

\- Production Brief

\- Rollenbasierte Agenten

\- Dependency Graph

\- Structured Artifacts

\- Guided Interview

\- Autonomous Mode



\## Wave 4 – Visible Media Production



\- Pixel-Art-Engine

\- Motion Graphics

\- Audio Engine

\- Character Engine

\- Browser Capture

\- Live Preview

\- Sichtbare Agentenoperationen



\## Wave 5 – Professional Editor



\- Kanonische Timeline

\- Editing Transactions

\- Agent Collaboration

\- Undo/Redo

\- Proxy Preview

\- Audio Mixer

\- Scene Inspector

\- Agent Follow Mode



\## Wave 6 – Quality and Cinema



\- Korrekte Quality Gates

\- Cinematic Review

\- Automatic Repair

\- End-to-End Demos

\- Performance Benchmarks



\## Wave 7 – Desktop Distribution



\- Installer

\- Portable EXE

\- ZIP

\- First-Run Wizard

\- Clean Environment Test

\- Release Manifest



Arbeite nach Abschluss einer Wave automatisch an der nächsten weiter.



Sind einzelne Tasks blockiert, beginne andere ausführbare Tasks.



Keine absichtliche Ausweitung des Umfangs durch irrelevante Features.



\---



\# 24. DEFINITION OF DONE



Die Gesamtmission ist erst abgeschlossen, wenn nachweislich:



1\. Faceless Studio AI als Desktopfenster startet.

2\. Das Backend automatisch gestartet wird.

3\. Mehrere Provider gleichzeitig verbunden werden können.

4\. Lokale Modelle verwendet werden können.

5\. Mindestens zwei unterschiedliche Backends innerhalb eines Produktionsjobs zusammenarbeiten.

6\. Agentenaktivitäten live sichtbar sind.

7\. Farbige Agentenmarkierungen tatsächliche Arbeitsereignisse abbilden.

8\. REA-Video ein echtes Referenzvideo analysieren kann.

9\. Aus einer Analyse eine wiederverwendbare Stilvorlage entsteht.

10\. Animierte Stilvorschauen existieren.

11\. Der Interview-Modus funktioniert.

12\. Ein einziger Prompt einen Production Graph erzeugt.

13\. Produktionsagenten tatsächliche Medienartefakte erzeugen.

14\. Neue Assets live in der Oberfläche erscheinen.

15\. Die Timeline echte Agentenänderungen darstellt.

16\. Der Benutzer eingreifen kann.

17\. Pause, Resume, Cancel und Recovery funktionieren.

18\. Echte Browser- beziehungsweise Softwareaufnahmen integriert werden können.

19\. Ein vollständiger Pixel-Art-Film entsteht.

20\. Ein vollständiges Tech-Video entsteht.

21\. Ein Werbevideo-Workflow funktioniert.

22\. Audio und Captions vollständig integriert sind.

23\. Keine finalen unmarkierten Platzhalter verwendet werden.

24\. Quality Gates auf tatsächlichen Messungen basieren.

25\. Die Anwendung im Rahmen der Laptop-Ressourcen stabil läuft.

26\. Setup-, Portable- und ZIP-Builds erzeugt und geprüft wurden.



Externe kontingentabhängige Funktionen dürfen als BLOCKED oder Assisted gekennzeichnet werden, aber niemals als vollständig funktionierend ausgegeben werden, wenn kein erfolgreicher Live-Test vorliegt.



\---



\# 25. SOFORTIGE AUSFÜHRUNG



Speichere diesen Auftrag als:



docs/AUTONOMOUS\_LIVE\_CINEMA\_MISSION.md



Verknüpfe ihn mit der bestehenden Milestone-2-Spezifikation und dem vorhandenen Progress Ledger.



Erstelle kompakte ausführbare Tasks.



Beginne mit Wave 1.



Priorisiere einen sichtbaren, startbaren Studio-Prototyp, der die bestehende Provider-Verwaltung und Agent Runtime tatsächlich zusammenführt.



Der Benutzer soll möglichst früh das entstehende Desktopprogramm öffnen und den realen Arbeitsfortschritt sehen können.



Nutze die vorhandenen Skills und Subagenten sinnvoll.



Keine weitere allgemeine Brainstorming-Phase.



Keine bloße Planung als Abschluss.



Keine simulierte Agentenarbeit.



Keine unnötige Neuerfindung vorhandener Komponenten.



Arbeite kontinuierlich bis zum größtmöglichen verifizierten Implementierungsstand.



Beginne nach jedem abgeschlossenen Arbeitspaket automatisch das nächste.



Bei unvermeidbaren Blockern sichere den Fortschritt und bearbeite unabhängige Teile.



VERLIERE DIE PRODUKTVISION NICHT AUS DEN AUGEN:



Ein einziges Prompt. Mehrere intelligente Produktionsagenten. Sichtbare Zusammenarbeit. Ein lebendiges Desktopstudio. Professionelle Videos.



BEGINNE JETZT.

