#!/usr/bin/env bash
# Auswahl-Reel (POV: zwei Zettel -> Wahl -> Auflösung), Schnitt nach Referenz-Timing.
# Nutzung: render.sh WAHL_CLIP.mov AUFLOESUNG_CLIP.mov MUSIK(.mp4/.wav) OUT.mp4
# iPhone-HLG (HDR) wird nach SDR/BT.709 getonemappt. Export 1080x1920, 60 fps, H.264, -14 LUFS.
set -euo pipefail
A="$1"; B="$2"; M="$3"; OUT="$4"
# Schnittliste: Datei In Out  (Schnitte auf den Beat der Musik: 1,5 s / 4,0 s Drop / 7,4 s)
# v3: Teil 1 als One-Take ohne Schnitt (5,5 s), Teil 2 ohne Lachen am Ende, Ende auf dem Beat (10,5 s)
SEGS=("0 0.0 5.5" "1 2.4 4.9" "1 5.5 8.0")
# Musik-Intro um INTRO_EXT s (3 Beats à 0,5 s) verlängern, damit der Drop auf dem Schnitt bei 5,5 s liegt
INTRO_EXT=${INTRO_EXT:-1.5}
SDR="zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
LOOK="scale=1080:1920:flags=lanczos,eq=saturation=1.06:contrast=1.03,unsharp=5:5:0.4,fps=60,setsar=1"
FC=""; CAT=""
for i in "${!SEGS[@]}"; do
  read -r src in out <<<"${SEGS[$i]}"
  FC+="[${src}:v]trim=${in}:${out},setpts=PTS-STARTPTS,${SDR},${LOOK}[v$i];"
  CAT+="[v$i]"
done
DUR=$(python3 -c "print(sum(float(s.split()[2])-float(s.split()[1]) for s in '''$(printf '%s\n' "${SEGS[@]}")'''.splitlines()))")
FC+="${CAT}concat=n=${#SEGS[@]}:v=1:a=0[v];"
FC+="[2:a]asplit[m1][m2];[m1]atrim=0:${INTRO_EXT},asetpts=PTS-STARTPTS[mi];[m2]asetpts=PTS-STARTPTS[mf];[mi][mf]acrossfade=d=0.03:c1=tri:c2=tri[mx];"
FC+="[mx]atrim=0:${DUR},asetpts=PTS-STARTPTS,afade=t=out:st=$(python3 -c "print($DUR-0.35)"):d=0.35,loudnorm=I=-14:TP=-1.5:LRA=11,volume=-1.2dB,aresample=48000[a]"
ffmpeg -v error -y -i "$A" -i "$B" -i "$M" -filter_complex "$FC" -map "[v]" -map "[a]" \
  -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -b:a 256k -movflags +faststart -t "$DUR" "$OUT"
echo "fertig: $OUT ($DUR s)"
