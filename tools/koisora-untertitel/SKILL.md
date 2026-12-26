---
name: koisora-untertitel
description: Erstellt animierte Untertitel im Koisora-Stil für Hochkant-Videos (1080x1920) - fette weiße Schrift, kursive leuchtende Akzentwörter in Blau, Grün oder Gelb, Wort-für-Wort-Einflug, Glow und Glanzstreifen, optional Comedy-Musik mit Ducking. Benutzen, wenn jemand Untertitel oder Captions "im Koisora-Stil", "wie beim Tisch-7-Video" oder mit diesem Paket möchte.
---

# Koisora-Untertitel

Benutze die fertigen Skripte. Schreibe den Renderer nicht neu und ändere die Stilwerte nur, wenn der Nutzer es verlangt: Der Look hängt an den genauen Werten. Antworte auf Deutsch.

## Voraussetzungen
- `ffmpeg` und `ffprobe` im PATH
- `pip install pillow numpy scipy faster-whisper`
- Das Sprachmodell für die Transkription wird beim ersten Lauf aus dem Internet geladen. Geht das nicht, den Nutzer nach dem Text fragen und die Zeiten gemeinsam festlegen.

## Ablauf
1. **Ansehen:** Mit ffmpeg eine Übersicht aus Standbildern machen. Schnitte finden: `ffmpeg -i VIDEO -vf "select='gt(scene,0.25)',showinfo" -f null -`
2. **Transkribieren:** `python scripts/transkribieren.py VIDEO` gibt jedes Wort mit Startzeit und 30er-Frame aus. Unsichere Wörter dem Nutzer nennen.
3. **Timeline schreiben:** `beispiel/timeline_tisch7.py` kopieren und nur `SEGMENTS` ersetzen (Regeln unten).
4. **Rendern:** `python scripts/untertitel.py timeline.py VIDEO aus.mp4 --akzent blau --schrift video`
5. **Prüfen:** Standbilder aus jedem Shot ansehen: Lesbarkeit, Ränder, nichts Wichtiges verdeckt. Dann das Video schicken.

Das Video muss im Format 9:16 sein, sonst wird es verzerrt. Andere Formate vorher zuschneiden.

## Timeline
```python
SEGMENTS = [
    ([(54, "Ich würde gerne", 0, 0), (65, "Tisch 7", 1, 1), (77, "bezahlen.", 2, 0)], 88),
    ([(374, "ein", 0, 0), (377, "80er", 1, 1), (385, "gelatzt.", 2, 0)], 403, 0.305),
]
```
Ein Segment ist `(Wortgruppen, Ausblend-Frame[, Oberkante])`, eine Wortgruppe `(Start-Frame, Text, Zeile, Akzent 0/1)`.

- Zeiten immer als **Sekunde × 30**, auch bei 60-fps-Videos.
- 1 bis 3 Zeilen pro Segment, höchstens etwa 17 Zeichen pro weißer Zeile. Erscheint eine Wortgruppe, wenn sie gesprochen wird.
- Meist **ein Akzentwort** pro Segment: Pointe, Zahl, Name oder Marke. Es steht in der Regel in einer eigenen Zeile.
- Der Einflug beginnt 3 Frames vor dem Start-Frame. Das Ausblenden dauert 4 Frames plus 2 pro Zeile. Zwischen zwei Segmenten etwa 8 Frames Abstand lassen, sonst überlappen sie.
- Nach einem Schnitt frühestens Schnitt-Frame + 3 als Start nehmen.
- **Position:** Oberkante als Anteil der Bildhöhe, Standard 0.597. Verdeckt der Text etwas Wichtiges, pro Segment einen anderen Wert setzen (im Tisch-7-Video 0.305 ab dem zweiten Shot, damit der Tisch frei bleibt).

## Optionen
- `--akzent blau` (Standard), `hellblau` (helleres Himmelblau wie „13,50 Euro“ im Tisch-7-Video, oben fast weiß; vom Nutzer für KoiSora bevorzugt, 26.12.2026), `gruen`, `gelb`. Weitere Farben in `ACCENTS` ergänzen: Glow-Farbe und Verlauf hell, mittel, dunkel.
- `--schrift video` (Standard): Segoe UI Bold und Georgia Bold Italic, **exakt wie im fertigen Tisch-7-Video**. Nur auf Windows vorhanden.
- `--schrift original`: Montserrat und Playfair Display aus diesem Paket, näher am Referenzvideo. Läuft überall, sieht aber anders aus als das Tisch-7-Video. Läuft der Chat nicht auf Windows, diese Option nehmen und dem Nutzer den Unterschied sagen.

## So ist der Look aufgebaut
- **Schrift:** weiß 90 px, Akzent 134 px und auf 74 % Breite gestaucht, enge Laufweite, Zeilenabstand 0,75. Zeilen berühren sich absichtlich.
- **Einflug:** 9 Frames, weich abbremsend, von unscharf zu scharf. Erste Wortgruppe von links, zweite von rechts unten, weitere von unten.
- **Ausblenden:** Zeile für Zeile von oben, unscharf werdend, ohne Bewegung.
- **Glow von unten nach oben:** Schatten (9 px versetzt), dunkler Halo, dreistufiges Leuchten, Farbverlauf, helle Oberkante. Danach läuft einmal ein diagonaler Glanzstreifen über das Wort.

## Musik (nur auf Wunsch)
`scripts/musik_tisch7.py` ist für das Tisch-7-Video komponiert: Schnitt bei 11,53 s, Länge 16,6 s. Für ein anderes Video muss die Musik neu arrangiert werden, das Skript dient dann als Vorlage.

Dafür werden zwei kostenlose Downloads gebraucht, vorher den Nutzer fragen:
- FluidSynth: https://github.com/FluidSynth/fluidsynth/releases (benutzt wurde 2.6.4)
- GeneralUser GS (30 MB): https://github.com/mrbumpy409/GeneralUser-GS

```
python scripts/musik_tisch7.py PFAD/fluidsynth PFAD/GeneralUser-GS.sf2 musik.wav
python scripts/mix.py timeline.py ORIGINALVIDEO aus.mp4 musik.wav fertig.mp4
```
`mix.py` liest `DUR`, `CUT`, `SPEECH` und `PEAK_KEEP` aus der Timeline. Lautstärke: `BASE_DB` (Musik gesamt) und `DUCK_DB` (Absenkung beim Sprechen).

**Geschmack des Nutzers:** verschmitzte Comedy, eher leise. Vor dem Reveal ein Aufladen, auf dem Schnitt aber kein Knall, Boom, Becken oder langer Hall, nur ein klarer Ton. Nicht zu viel auf einmal.

## Lizenzen
Montserrat (© 2011 The Montserrat Project Authors) und Playfair Display (© 2017 The Playfair Display Project Authors) stehen unter der SIL Open Font License 1.1: https://openfontlicense.org
