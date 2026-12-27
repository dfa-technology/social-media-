# Motion-Graphic-Video: AusZeit Website-Relaunch

Graphic-Motion-Video im Stil der Referenz „Spotify-Konzept“ (R15), umgesetzt mit Farben, Schriften und Bildern der neuen AusZeit-Website.
Format 1080 × 1920, 60 fps, ca. 23 s, für das DFA-Story-Highlight.

## Stil (aus der Referenz übernommen)

- Hintergrund: weicher, wandernder Farbverlauf (hier AusZeit-Oliv `#8baa51` und Waldgrün statt Spotify-Grün), feines Korn, Vignette
- Text-Beats: ein Satz, mittlere Größe, ein Akzentwort farbig. Buchstaben kommen gesperrt und unscharf und ziehen sich zusammen
- Kamerafahrten mit Bewegungsunschärfe, Schwenk von Satz zu Satz, Zoom in ein Element (Button), das zum nächsten Zustand wird (Häkchen, Toast)
- Gekippte Bilderwand, UI-Karten, die aus der Unschärfe kommen, Logo am Anfang und Ende
- Sound nur bei Bewegung: Whoosh, Klick, Chime, dazu ein leises, selbst erzeugtes Musik-Bett (lizenzfrei)

## Ablauf v2 (Szenen, 26 s)

| Zeit | Szene | Text |
| --- | --- | --- |
| 0,0–1,9 | Logo zeichnet sich, Unterzeile kommt dazu | AusZeit · Restaurant & Biergarten |
| 1,7–3,4 | Schwenk von Satz zu Satz | „Die neue Website“ → *„ist online.“* |
| 3,6–7,9 | Adresszeile tippt auszeit-kelsterbach.de, Enter, Browser mit Desktop-Aufnahme, LIVE-Badge | „Sieht nach *AusZeit aus.*“ |
| 8,0–10,8 | Gerichte-Reihe fährt durch | „Worauf hast du *Lust?*“ |
| 10,7–13,2 | Gekippte Wand aus Website-Ausschnitten und Fotos | „Drinnen gemütlich. *Draußen entspannt.*“ |
| 13,3–17,2 | Handy, Gerichte-Karussell in Farben, Zoom auf „Reservieren“ | „Läuft auf dem Handy *rund.*“ |
| 17,2–19,3 | Button wird Häkchen, Toast „Tischanfrage gesendet.“ | „Tisch anfragen? *Schnell gefunden.*“ |
| 19,4–22,1 | Bewertungskarte, Zitate leuchten nacheinander auf | „Das sagen *unsere Gäste.*“ |
| 22,3–26,1 | Logo, „Jetzt online“, URL, Credit | auszeit-kelsterbach.de · Website · DFA Technology |

Sound v2: Soundeffekte aus dem vom Team gelieferten „Just Sfx“-Video (Enter, einzelne Tastenanschläge, Whoosh, Swish, UI-Pop, Sci-Fi-UI, Cinematic), Musik-Bett selbst erzeugt. Pfad der Samples in `audio.py` (`D=`) anpassen.

Learning: GSAP-Filter-Tweens von `none` auf `brightness(x)` starten bei brightness(0) → schwarze Bilder. Immer `brightness(1)` als Startwert setzen.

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
