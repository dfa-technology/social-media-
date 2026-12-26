"""Comedy-Musik fuer das Tisch-7-Video (Endfassung), als MIDI geschrieben und mit FluidSynth gerendert.

Takt 1-4 d-Moll, schleichend | Takt 5 Aufstieg + Aufladen (Reverse-Cymbal, Snare-Wirbel) |
Schnitt: nur ein Glockenton, kein Einschlag | Takt 6-7 Humpa-Marsch D-Dur | Takt 8 "ba-dum".
Das Tempo ergibt sich aus CUT, damit der Schnitt auf Takt 6 faellt.
Aufruf: python musik_tisch7.py <fluidsynth-programm> <GeneralUser-GS.sf2> <ausgabe.wav>
"""
import os, sys, random, struct, subprocess


CUT = 11.5333
BARS_BEFORE_CUT = 5
BPM = 60 / (CUT / (BARS_BEFORE_CUT * 4))      # ~104.06
TPB = 480                                      # ticks pro Viertel
BAR = TPB * 4
E = TPB // 2                                   # Achtel
random.seed(7)

N = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
N.update({"Db": 1, "Eb": 3, "Gb": 6, "Ab": 8, "Bb": 10})


def p(name):  # "D3" -> MIDI-Nummer
    return 12 * (int(name[-1]) + 1) + N[name[:-1]]


events = []  # (tick, order, bytes)


def note(ch, tick, dur, pitch, vel, human=True):
    if human:
        tick += random.randint(-10, 10)                 # leichtes menschliches Timing (~±12 ms)
        vel += random.randint(-7, 7)
    tick = max(0, tick)
    vel = max(1, min(127, vel))
    pitch = p(pitch) if isinstance(pitch, str) else pitch
    events.append((tick, 1, bytes([0x90 | ch, pitch, vel])))
    events.append((tick + dur, 0, bytes([0x80 | ch, pitch, 0])))


def cc(ch, tick, num, val):
    events.append((tick, 0, bytes([0xB0 | ch, num, val])))


PROG = {0: 45, 1: 32, 2: 70, 3: 71, 4: 58, 5: 9, 6: 61}  # Pizz, Akustikbass, Fagott, Klarinette, Tuba, Glockenspiel, Brass
for ch, prog in PROG.items():
    events.append((0, 0, bytes([0xC0 | ch, prog])))
    cc(0, 0, 0, 0)
# Mix: Lautstärke, Panorama, Hall
for ch, (vol, pan, rev) in {0: (92, 50, 50), 1: (100, 64, 30), 2: (96, 76, 45), 3: (80, 40, 50),
                            4: (104, 64, 35), 5: (70, 84, 70), 6: (96, 64, 55), 9: (78, 64, 40)}.items():
    cc(ch, 0, 7, vol); cc(ch, 0, 10, pan); cc(ch, 0, 91, rev)

DR = 9
CLAVE, WOOD_HI, WOOD_LO, SNARE, CRASH, HAT, SHAKER, KICK, TRI = 75, 76, 77, 38, 49, 42, 70, 36, 81


def bar(i):
    return i * BAR


# ---------------- Teil A: innen, d-Moll (Takt 1-4) ----------------
roots = ["D2", "D2", "G2", "A2"]
fifths = ["A2", "A2", "D3", "E3"]
chords = [["F3", "A3", "D4"], ["F3", "A3", "D4"], ["G3", "Bb3", "D4"], ["G3", "A3", "C#4"]]
for b in range(4):
    t = bar(b)
    note(1, t, E, roots[b], 78)                       # gezupfter Bass auf 1 und 3
    note(1, t + 2 * TPB, E, fifths[b], 70)
    for beat in range(4):                             # Pizzicato-Akkorde auf den Offbeats
        for k, pc in enumerate(chords[b]):
            note(0, t + beat * TPB + E + k * 4, E // 2, pc, 52 if beat % 2 else 58)
    if b % 2 == 1:                                    # Holzblock-"tock" am Taktende
        note(DR, t + 3 * TPB + E, 60, WOOD_HI, 50)
    note(DR, t + TPB, 60, SHAKER, 28); note(DR, t + 3 * TPB, 60, SHAKER, 28)

melA = [["D3", None, "F3", None, "A3", None, "G#3", "A3"],
        ["Bb3", None, "A3", None, "F3", None, None, None],
        ["G3", None, "Bb3", None, "D4", None, "C#4", "D4"],
        ["E4", None, "C#4", None, "A3", None, None, None]]
for b, row in enumerate(melA):
    for i, n in enumerate(row):
        if n:
            note(2, bar(b) + i * E, int(E * 0.55), n, 66 if i % 2 == 0 else 58)   # staccato, Zehenspitzen

# ---------------- Takt 5: chromatischer Aufstieg + Snare-Wirbel ----------------
b = 4
rise = ["A3", "Bb3", "B3", "C4", "C#4", "D4", "D#4", "E4"]
for i, n in enumerate(rise):
    v = 58 + i * 6
    note(2, bar(b) + i * E, int(E * 0.6), n, v)
    note(3, bar(b) + i * E, int(E * 0.6), p(n) + 12, v - 6)
note(1, bar(b), E, "Bb2", 80); note(1, bar(b) + 2 * TPB, E, "A2", 84)
for beat, ch_ in enumerate([["F3", "Bb3", "D4"], ["F3", "Bb3", "D4"], ["E3", "A3", "C#4"], ["E3", "G3", "C#4"]]):
    for k, pc in enumerate(ch_):
        note(0, bar(b) + beat * TPB + E + k * 4, E // 2, pc, 60 + beat * 6)
# Aufladen vor dem Reveal: Reverse-Cymbal + leiser Snare-Wirbel, enden genau auf dem Schnitt - OHNE Einschlag danach
events.append((0, 0, bytes([0xC0 | 8, 119])))
cc(8, 0, 7, 92); cc(8, 0, 10, 64); cc(8, 0, 91, 20)
rc = int(1.40 / (60 / BPM) * TPB)                     # Sample-Höhepunkt nach 1,40 s
note(8, bar(5) - rc, rc + 30, "C4", 96, human=False)
for i in range(24):                                   # Snare-Wirbel über die letzten 1,5 Beats, sanftes crescendo
    note(DR, bar(5) - int(1.5 * TPB) + i * (TPB // 16), 30, SNARE, 22 + i * 2, human=False)

# ---------------- Teil B: draußen, D-Dur (Takt 6-7) ----------------
b = 5
t = bar(b)
# Reveal clean: kein Becken, keine Kick, kein Bläser-Stab - nur ein klarer Glockenspiel-Ton, dann setzt der Marsch ein
note(5, t, TPB, "D6", 70, human=False)

tuba = [("D2", 0), ("A1", 2), ("D2", 4), ("A1", 6),       # Takt 6 Humpa
        ("G1", 8), ("D2", 10), ("A1", 12), ("E2", 14)]    # Takt 7
for n, e8 in tuba:
    note(4, t + e8 * E, int(E * 0.8), n, 92)
offs = [["F#3", "A3", "D4"]] * 4 + [["G3", "B3", "D4"]] * 2 + [["G3", "A3", "C#4"]] * 2
for i, ch_ in enumerate(offs):                         # Pizz-"pa" auf den Offbeats
    for k, pc in enumerate(ch_):
        note(0, t + i * E * 2 + E + k * 4, E // 2, pc, 68)
for i in range(16):
    if i % 2 == 1:
        note(DR, t + i * E, 50, HAT, 40)
    if i % 4 == 2:
        note(DR, t + i * E, 60, CLAVE, 46)

melB = ["D3", "F#3", "A3", None, "B3", "A3", "F#3", None,     # Takt 6
        "G3", None, "B3", "D4", "C#4", None, "E3", None]       # Takt 7
for i, n in enumerate(melB):
    if n:
        note(2, t + i * E, int(E * 0.6), n, 80 if i % 2 == 0 else 70)
for i, n in [(2, "A5"), (4, "B5"), (8, "G5"), (11, "D6"), (12, "C#6")]:
    note(5, t + i * E, E, n, 62)                       # Glockenspiel-Funkeln auf Akzenten

# ---------------- Takt 8: Schluss-Button "ba-dum" ----------------
b = 7
t = bar(b)
pick = t - E // 2
for ch_, n in [(4, "A1"), (2, "A2"), (1, "A2")]:
    note(ch_, pick, E // 3, n, 92, human=False)        # "ba-"
for ch_, n in [(4, "D2"), (2, "D3"), (1, "D2")]:
    note(ch_, t, int(TPB * 1.2), n, 110, human=False)  # "-dum"
for pc in ["D3", "F#3", "A3", "D4"]:
    note(6, t, int(TPB * 0.6), pc, 100, human=False)
    note(0, t, E, p(pc) + 12, 90, human=False)
note(5, t, TPB * 3, "D6", 95, human=False); note(5, t, TPB * 3, "F#6", 70, human=False)
note(DR, t, 100, KICK, 80, human=False)                # kein Becken/Triangel-Nachhall
END = t + TPB * 3


def write_midi(path):
    ev = sorted(events, key=lambda e: (e[0], e[1]))
    tempo = int(60_000_000 / BPM)
    data = bytearray(b"\x00\xFF\x51\x03" + tempo.to_bytes(3, "big"))
    last = 0
    for tick, _, msg in ev:
        d = tick - last
        last = tick
        vl = bytearray([d & 0x7F])
        d >>= 7
        while d:
            vl.insert(0, (d & 0x7F) | 0x80)
            d >>= 7
        data += vl + msg
    data += b"\x00\xFF\x2F\x00"
    with open(path, "wb") as f:
        f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, TPB))
        f.write(b"MTrk" + struct.pack(">I", len(data)) + data)


if __name__ == "__main__":
    FS, SF2, out = (os.path.abspath(x) for x in sys.argv[1:4])
    mid = os.path.splitext(out)[0] + ".mid"
    write_midi(mid)
    subprocess.run([FS, "-ni", "-q", "-r", "48000", "-g", "0.7",
                    "-o", "synth.reverb.active=1", "-o", "synth.reverb.room-size=0.35",
                    "-o", "synth.reverb.damp=0.35", "-o", "synth.reverb.width=0.9", "-o", "synth.reverb.level=0.25",
                    "-o", "synth.chorus.active=0",
                    "-F", out, SF2, mid], check=True)
    print("ok", out, f"bpm={BPM:.2f}")
