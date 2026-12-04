# Visual QA

## Tatsächlich betrachtete Bilder

- Commercial: `artifacts/evidence/production/comm_1.0.png`, `comm_2.5.png`,
  `comm_4.2.png`, `comm_7.5.png`, `comm_14.0.png`
- What-if: `artifacts/evidence/production/wi_5.png`, `wi_45.png`,
  `wi_85.png`, `wi_115.png`
- Templates: `artifacts/templates/contact_sheet.png`
- Effekte: `bloom_compare.png`, `teal_orange_compare.png`,
  `lower_third_compare.png`, `halation_compare.png`
- Studio/Templates/REA: `artifacts/evidence/screenshots/final/*.png`

## Behobene visuelle Fehler

1. **Bloom/Halation violetter Wash** — `blend` lief in YUV. Fix:
   `format=gbrp` vor Screen-Blend, `format=yuv420p` danach; neu gerendert und
   erneut betrachtet.
2. **Layouts in Templates/Commercial verschoben** — `drawbox` nutzte `h`
   (Box-Höhe) statt `ih` (Bildhöhe). Alle betroffenen Boxen umgestellt.
3. **What-if Kapitel 4 wirkte wie ein Produkt** — Stage-Visual durch
   Orbit-Visual mit Ozean-Palette ersetzt (planetare Ringe + Äquatorlinie).
4. **Templates-Galerie**: vertikale Karten zu groß, rohe Kategorienamen,
   Vorschauen auf Frame 0. Fix: max-height 320 px, Labels, Seek auf 1,4 s.
5. **Studio-Header brach um** — nowrap, kompaktere Buttons, responsive
   Breakpoints bei 1280/1060/880 px.
6. **Video-Platzhalter lag über dem Player** — `[hidden]` wurde von
   `display:flex` überschrieben; explizite Regel ergänzt.
7. **Inspektor zeigte „Intro Cinematic“ ohne Auswahl** — Default-Werte
   entfernt, leere Auswahl wird geleert.
8. **Produktions-Dropdown war leer** — falsches Manifestfeld (`path` statt `quality.path`); beide Filme sind jetzt auswählbar und spielbar.
9. **Übergang war unsichtbar** — der stumme Karten-Render zeichnet jetzt eine orange Markerlinie mit „DISSOLVE 30F“; verifiziert an `transition_marker.png`.
10. **Gain-Regler ohne Wirkung** — aus dem Inspektor entfernt, statt eine hörbare Funktion vorzutäuschen.
11. **Agentenzähler statisch „4 aktiv“** — wird aus echten Events berechnet;
   Label „Zuletzt aktiv“ statt „Aktiv“.

## Was die Screenshots nicht beweisen

- Sie zeigen keine zeitliche Abfolge; Animationen wurden vom Browser für den
  Screenshot pausiert.
- Die native EXE mit Edge-App-Fenster kann mit den vorhandenen Browser-Tools
  nicht abgelichtet werden; dort wurde der Server per HTTP und das Fenster
  über den Prozess-Parameter geprüft (siehe `RELEASE_STATUS.md`).
- Die 931-px-Screenshots des Panels enthalten schwarzen Rand durch die
  Screenshot-Skalierung; das DOM wurde separat mit 1280×800 bzw. 1600×900
  vermessen (App-Container exakt viewportgroß).
