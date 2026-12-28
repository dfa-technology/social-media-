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
| 13,3–17,2 | Echtes iPhone 16 Pro (Apple-Rahmen), Website scrollt von Hero bis „Worauf hast du Lust?“, Zoom auf „Reservieren“ | „Läuft auf dem Handy *rund.*“ |
| 17,2–19,3 | Button wird Häkchen, Toast „Tischanfrage gesendet.“ | „Tisch anfragen? *Schnell gefunden.*“ |
| 19,4–22,1 | Bewertungskarte, Zitate leuchten nacheinander auf | „Das sagen *unsere Gäste.*“ |
| 22,3–25,6 | Logo, „Jetzt online“, URL | auszeit-kelsterbach.de |
| 25,6–28,6 | DFA-Abspann: dunkler Grund, DFA-Logo (Original-Grün, von dfa-technology.de/dfa-logo-transparent.png nach assets/dfa_logo.png) | „Erstellt von“ |

Sound v5 (Premium-minimal, wie Referenz: ca. 5 Sounds in 15 s, nie derselbe Sound zweimal): Logo = leiser Shimmer · Suchleiste = Tastatur + Enter · Teller = leiser Pop beim Landen + „Short Whoosh“ aus dem Whoosh-Pack-Video beim Durchfahren · Bilderwand = einziger Swish · Reservieren = Klick + heller Check-in-Ding (zwei Glockentöne F#6→B6) · Bewertungen = drei Ticks · End-Logo = weicher Thump · DFA-Logo = sehr leiser Tick. Keine Sounds bei normalen Szenenwechseln.

Sound v2: Soundeffekte aus dem vom Team gelieferten „Just Sfx“-Video (Enter, einzelne Tastenanschläge, Whoosh, Swish, UI-Pop, Sci-Fi-UI, Cinematic), Musik-Bett selbst erzeugt. Pfad der Samples in `audio.py` (`D=`) anpassen.

Handy-Rahmen: iPhone 16 Pro Black Titanium aus github.com/jamesjingyi/mockup-device-frames (Quelle: Apple Design Resources), nach `assets/iphone16pro.png`. Scroll-Bilder: `node scrollcap2.js` (Viewport 402×836 @3x, Header separat als PNG, alle 12 px ein Bild; im Video wird zwischen den Bildern pixelgenau verschoben).

Learning: Die Sektion „Worauf hast du Lust?“ ist beim Scrollen festgepinnt und dreht die Teller. Scroll endet deshalb direkt davor.

Learning: GSAP-Filter-Tweens von `none` auf `brightness(x)` starten bei brightness(0) → schwarze Bilder. Immer `brightness(1)` als Startwert setzen.

Musik v8: `python3 music115.py music115.npy 28.6` erzeugt einen lizenzfreien Groove nach Vorbild der Kunden-Referenz (115 BPM, h-Moll, 808-Bass, Kick, Clap, geswingte Hi-Hats, E-Piano mit Sidechain). Arrangement aufs Video gelegt: Pause beim Tippen, Drop auf Enter (5,2 s), letzter Schlag aufs End-Logo, danach nur Fläche. `audio.py` lädt `music115.npy`.

Musik v9 (Original aus dem Referenz-TikTok von @dnyxstudios, „original sound“, 114,08 BPM):
1. `python3 clean_music.py tiktok_48k.wav tt_loop.wav tt_removed.wav`: entfernt die eingebauten Soundeffekte (Tippen, Whoosh, Sweep, Glitzer) per Wiederholungs-Vergleich der 4 Haupttakte (nur über 300 Hz, Bass und Kick bleiben). Ergebnis: sauberer 4-Takt-Loop (8,4 s).
2. `python3 arrange_tt.py tt_loop.wav music_tt.npy 28.6`: legt den Loop unters Video, Downbeat mit starkem Kick genau auf Enter (5,19 s), Filter-Intro, Senke beim Tippen, Filter + Fade unter dem DFA-Abspann.
3. Beat-Sync: `window.WARP` in index.html verschiebt alle Schlüsselmomente (Übergänge, Teller, Klick, Ding, Bewertungen, End-Logo, DFA-Logo) auf den nächsten Beat, die Animationen dazwischen werden minimal gestreckt. `audio.py` nutzt dieselbe Tabelle für die Soundeffekte.

Version ohne Musik: dieselben Effekte, ohne Musik-Bett, auf Spitze −1,5 dB normalisiert (ca. −21 LUFS), damit die Musik in Instagram/TikTok über die App darübergelegt werden kann.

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
