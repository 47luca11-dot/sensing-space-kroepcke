# Stimmen: Higgsfield-Kosten und Alternativen (Stand 14.12.2026)

## Higgsfield (Lucas Konto)
- Kontostand: 0,25 Credits, Free-Plan.
- Eine kurze TV-Zeile (elevenlabs, Stimme „Sterling“) kostet laut Kostenschätzung 0,3 Credits, also reicht das Guthaben für keine Zeile.
- Alle 54 Prolog-Zeilen kosten grob 15–20 Credits.
- Preise aus der Higgsfield-Preisabfrage vom 14.12.:

| Plan | Erster Monat | Danach | Jährlich | Credits pro Monat |
|---|---|---|---|---|
| Plus | 39 € | 49 € | 25 € | 1000 |
| Ultra | 79 € | 129 € | 45 € | 3000 |

- Plus wäre für Sprache allein etwa 50-mal zu viel. Lohnt sich nur, wenn Higgsfield auch für Video und Bilder genutzt wird.

## ElevenLabs direkt
- Higgsfield benutzt intern ElevenLabs.
- Der Free-Plan gibt 10 000 Credits pro Monat, etwa 10 Minuten Sprache. Das reicht für alle TV-Zeilen.
- Free ist nur nicht-kommerziell und mit Namensnennung erlaubt. Kommerziell ab Starter (wenige $ im Monat).

## Kostenlos und lokal (läuft auf der RTX 5070)
- **Kokoro** (Apache 2.0): sehr gutes Englisch, schneller als Echtzeit sogar auf der CPU. Kein Stimmen-Klonen, aber viele fertige Stimmen. Gut für den TV-Sprecher.
- **Stimmen klonen aus Lucas Aufnahmen**:
  - Fish Speech / OpenAudio, CosyVoice 2 und XTTS v2: XTTS-Gewichte sind nur nicht-kommerziell.
  - Chatterbox (MIT): seit August 2026 nicht mehr gepflegt, läuft aber.
  - Mit 10–30 s sauberer Aufnahme je Person kann man fehlende oder geänderte Zeilen in deren eigener Stimme nachsprechen lassen.
  - Lizenz der Gewichte vor einer Veröffentlichung prüfen.
- **TV-Stimme gleich lassen, nur Englisch**: die vorhandenen deutschen „Sterling“-WAVs (`Import/stimmen/fertig`) als Klon-Vorlage nehmen und die englischen Zeilen lokal erzeugen. Alternativ den ElevenLabs-Free-Plan mit derselben Bibliotheksstimme nutzen.

## Empfehlung
1. Figuren: Lucas echte Aufnahmen (kommen am 15.12.) direkt einbauen. Aufnahmeliste: `DIALOGE_EN.md`.
2. TV und Kleingedrucktes: lokal klonen aus den Sterling-WAVs oder mit Kokoro. Kein Higgsfield-Abo nötig.
3. Spätere Textänderungen: lokales Klonen aus den Aufnahmen, damit nicht jede Änderung eine neue Aufnahme braucht.

Quellen:
- https://higgsfield.ai/blog/higgsfield-pricing-explained
- https://elevenlabs.io/pricing
- https://elevenlabs.io/docs/overview/administration/billing
- https://www.assemblyai.com/blog/free-open-source-text-to-speech
- https://www.cekura.ai/blogs/open-source-tts
- https://pinggy.io/blog/best_open_source_self_hosted_text_to_speech_models/
