# Motion-Graphic-Video: AusZeit Website-Relaunch

Graphic-Motion-Video im Stil der Referenz „Spotify-Konzept“ (R15), umgesetzt mit Farben, Schriften und Bildern der neuen AusZeit-Website.
Format 1080 × 1920, 60 fps, ca. 23 s, für das DFA-Story-Highlight.

## Stil (aus der Referenz übernommen)

- Hintergrund: weicher, wandernder Farbverlauf (hier AusZeit-Oliv `#8baa51` und Waldgrün statt Spotify-Grün), feines Korn, Vignette
- Text-Beats: ein Satz, mittlere Größe, ein Akzentwort farbig. Buchstaben kommen gesperrt und unscharf und ziehen sich zusammen
- Kamerafahrten mit Bewegungsunschärfe, Schwenk von Satz zu Satz, Zoom in ein Element (Button), das zum nächsten Zustand wird (Häkchen, Toast)
- Gekippte Bilderwand, UI-Karten, die aus der Unschärfe kommen, Logo am Anfang und Ende
- Sound nur bei Bewegung: Whoosh, Klick, Chime, dazu ein leises, selbst erzeugtes Musik-Bett (lizenzfrei)

## Ablauf (Szenen)

| Zeit | Szene | Text |
| --- | --- | --- |
| 0,0–1,9 | Logo zeichnet sich, Unterzeile kommt dazu | AusZeit · Restaurant & Biergarten |
| 1,7–3,4 | Schwenk von Satz zu Satz | „Zeit für“ → *„gute Momente.“* |
| 3,6–6,2 | Gerichte-Reihe fährt durch | „Worauf hast du *Lust?*“ |
| 6,3–8,8 | Gekippte Wand aus Website-Ausschnitten und Fotos | „Drinnen gemütlich. *Draußen entspannt.*“ |
| 8,8–11,4 | Desktop-Aufnahme, Zoom auf „Tisch reservieren“ | „Sieht nach *AusZeit aus.*“ |
| 11,4–13,8 | Button wird Häkchen, Toast „Tischanfrage gesendet.“ | „Tisch anfragen? *Schnell gefunden.*“ |
| 13,8–16,4 | Handy-Ansicht, Gerichte-Karussell in Farben | „Läuft auf dem Handy *rund.*“ |
| 16,4–19,3 | Bewertungskarte, Zitate leuchten nacheinander auf | „Das sagen *unsere Gäste.*“ |
| 19,4–23,0 | Logo, Credit | Website-Relaunch · DFA Technology |

Alle Texte stammen von der Website oder aus der freigegebenen Kundenstimme („Sieht nach Auszeit aus, läuft auf dem Handy rund …“). Bewertungen: echte Google-Zitate von der Website.

## Bauen

```bash
npm i gsap@3 sharp
bash prep_assets.sh "<Bildschirmaufnahme.mov>"   # Website-Assets + Clips nach ./assets
node mobcap.js && node mobtop.js                  # Mobile-Screenshots nach ./mob, dann mob_*.png nach assets kopieren
node render.js stills 1,5,9,12,15,18,21 st        # Vorschaubilder
bash runall.sh                                    # 4 Teile parallel rendern → video_noaudio.mp4
python3 audio.py mix_raw.wav                      # Musik + SFX
```

Danach Ton anlegen und auf −14 LUFS normalisieren (siehe Befehl in `runall.sh`-Kommentar bzw. Notion-Notiz).

`render.js` setzt die GSAP-Timeline Bild für Bild (deterministisch) und mittelt in schnellen Passagen (`window.FAST`) fünf Unterbilder für echte Bewegungsunschärfe.
