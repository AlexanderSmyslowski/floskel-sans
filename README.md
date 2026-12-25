# Floskel Grotesk

**Eine 81 KB kleine Open-Source-Schriftart, die typisch deutsche KI-Floskeln direkt beim Tippen rot unterstreicht – 100 % OpenType, 0 Zeilen JavaScript.**

Live ausprobieren: **[alexandersmyslowski.github.io/floskel-grotesk](https://alexandersmyslowski.github.io/floskel-grotesk/)**

![Floskel Grotesk Vorschau](docs/og-preview.png)

## Was die Schriftart kann

- **111 typisch deutsche KI-Floskeln** (70 Phrasen wie *„In der heutigen Zeit“*, *„Tauchen Sie ein“*, *„auf das nächste Level“* und 41 Stämme wie *nahtlos*, *ganzheitlich*, *maßgeschneidert*, *Synergie*).
- **Echte deutsche Wortgrenzen & Endungen:** *„19 % Mehrwertsteuer“* bleibt sauber – *„Mehrwert“*, *„nahtlose“*, *„nahtlosen“* und *„ganzheitliches“* werden komplett bis zum Wortende markiert.
- **0 Zeilen JavaScript, 100 % offline:** Läuft in Safari, Chrome, Firefox, Apple Notes, Pages und Figma – ganz ohne Erweiterung und ohne Cloud.
- **Rote Wellenlinie per `COLR`/`CPAL` v0:** Der Buchstabe behält die normale Textfarbe, nur die Wellenlinie darunter erscheint rot (mit sauberem Schwarz-Weiß-Fallback in Programmen ohne Farbschrift-Unterstützung).

## Installieren

- **macOS / Windows:** [FloskelGrotesk-Regular.ttf](docs/FloskelGrotesk-Regular.ttf) herunterladen und doppelt anklicken.
- **Web:** [FloskelGrotesk-Regular.woff2](docs/FloskelGrotesk-Regular.woff2) (81 KB) per `@font-face` einbinden und `font-feature-settings: "calt" 1;` aktivieren.

## Wie man Floskel Grotesk im Alltag am besten nutzt

1. **Beim Gegenlesen kurz umschalten (macOS / Windows):** Text in Apple Notes, Pages, Word oder Figma markieren, kurz auf *Floskel Grotesk* umstellen und jede rot unterstrichene Floskel umschreiben. Vor dem Versand einfach wieder auf die normale Schrift stellen.
2. **Als feste Verbotsliste für KI-Agenten & Prompts:** Die offene Liste [`corpus/floskeln.json`](corpus/floskeln.json) direkt in eigene System-Prompts oder Team-Regeln verlinken, damit KI-Entwürfe für E-Mails, Angebote und Websites gar nicht erst in Werbefloskeln abrutschen.
3. **Als 0-€-„Floskeln prüfen“-Schalter in eigenen Web-Apps:** In Textfeldern für E-Mails, Angebote oder Beiträge genügt ein schlichter CSS-Umschalter auf `Floskel Grotesk` (81 KB) – komplett offline, ohne KI-Aufruf und ohne Datenschutz-Risiko.

## Eigene Floskeln ergänzen & neu bauen

Alle Einträge liegen in [`corpus/floskeln.json`](corpus/floskeln.json). Pull Requests für weitere unverkennbare deutsche KI-Floskeln (ohne falsche Treffer im normalen Alltag) sind willkommen.

```bash
uv run --with fonttools --with brotli python3 scripts/build.py
```

## Inspiration & Lizenz

Inspiriert von [Slop Sans](https://x.com/michael_chomsky/status/2135554079753711864) – umgesetzt für Deutsch von [CommCats](https://commcats.de).

Abgeleitet aus IBM Plex Sans unter der **SIL Open Font License 1.1** (siehe [`LICENSE`](LICENSE)). Der geschützte Name „Plex“ wird nicht verwendet.
