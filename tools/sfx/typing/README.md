# Tastatur-Sound (wie im AusZeit-Video)

- `typing.wav`: Original vom Team (1,3 s, 48 kHz, Stereo)
- `key_00.wav` – `key_10.wav`: einzeln herausgeschnittene Anschläge (Peak auf 0 dBFS normalisiert, 12 ms Ausblende)

Einsatz: pro getipptem Buchstaben ein Anschlag, rotierend `key_{(i*7)%11:02d}`, damit nie zweimal hintereinander derselbe Klang kommt. Lautstärke leicht variieren (80–100 %). Etwa 3–6 dB über dem Musik-Bett.
Beispiel: `tools/koisora-neujahr/audio5.py`
