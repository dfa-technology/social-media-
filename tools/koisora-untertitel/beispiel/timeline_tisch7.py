# Timeline für copy_740A0809-...MOV  (Transkript per Whisper, Frames auf 30-fps-Basis = Sekunde * 30)
# (in_frame, text, zeile, gelb) ; Segment = (chunks, out_frame[, oberkante als Anteil der Bildhöhe])
# Schnitt zum 2. Shot bei 11,53 s (Frame 346): ab da Captions oben über der Tür, damit der Tisch frei bleibt
TOP2 = 0.305
SEGMENTS = [
    ([(16, "Hi.", 0, 0), (41, "Servus.", 1, 0)], 47),
    ([(54, "Ich würde gerne", 0, 0), (65, "Tisch 7", 1, 1), (77, "bezahlen.", 2, 0)], 88),
    ([(96, "Ja,", 0, 0), (100, "Sekunde.", 1, 0)], 124),
    ([(133, "Das macht dann", 0, 0), (158, "13,50 Euro", 1, 1), (204, "bitte.", 2, 0)], 212),
    ([(220, "Warte.", 0, 0)], 245),
    ([(269, "Ja,", 0, 0), (284, "stimmt so.", 1, 1)], 302),
    ([(307, "Oh,", 0, 0), (319, "danke.", 1, 0)], 336),
    ([(350, "Boah,", 0, 0), (352, "bei", 0, 0), (354, "Ikea", 1, 1), (358, "hat mir safe", 2, 0)], 366, TOP2),
    ([(374, "ein", 0, 0), (377, "80er", 1, 1), (385, "gelatzt.", 2, 0)], 403, TOP2),
    ([(408, "Maximaler", 0, 0), (420, "Preis für einen", 1, 0), (434, "Tisch.", 2, 1)], 470, TOP2),
]

# ---- nur fuer mix.py (Sekunden) ----
DUR = 16.633
CUT = 11.5333                          # Schnitt = Reveal
SPEECH = [(0.54, 0.94), (1.38, 3.74), (4.42, 7.56), (8.98, 9.80), (10.24, 10.80), (11.44, 13.18), (13.60, 14.70)]
PEAK_KEEP = [(16.05, 16.633, 0.0)]     # Schluss-Akzent nicht absenken: (von, bis, erlaubte Absenkung in dB)
