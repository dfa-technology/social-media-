#!/bin/bash
# render.sh IN OUT HOOKSOUND(0/1) "a:b a:b ..."
IN="$1"; OUT="$2"; HOOK=$3; SEGS="$4"; T=/tmp/claude-0/s/493200632505/scratchpad/tools
args=(); fc=""; i=0; cat=""; total=0; first=""
for s in $SEGS; do a=${s%:*}; b=${s#*:}; d=$(printf "%.3f" $(echo "$b-$a"|bc))
 [ -z "$first" ] && first=$d
 args+=(-ss $a -t $d -i "$IN")
 fc+="[$i:v]scale=1080:1920:flags=lanczos,eq=contrast=1.05:saturation=1.12:gamma=1.03,unsharp=5:5:0.6,fps=60,setpts=PTS-STARTPTS,trim=duration=$d[v$i];"
 cat+="[v$i]"; total=$(echo "$total+$d"|bc); i=$((i+1)); done
python3 -I $T/ambient.py "${OUT%.mp4}_music.wav" $total
args+=(-i "${OUT%.mp4}_music.wav"); m=$i
fc+="${cat}concat=n=$i:v=1:a=0[v];"
if [ "$HOOK" = 1 ]; then
 fe=$(printf "%.3f" $(echo "$first-0.25"|bc))
 fc+="[0:a]atrim=0:$first,asetpts=PTS-STARTPTS,loudnorm=I=-12:TP=-1.5,afade=t=out:st=$fe:d=0.25,aresample=48000,apad[h];"
 fc+="[$m:a]lowpass=f=3200,volume='if(lt(t,$first),0.35,1)':eval=frame[mu];[h][mu]amix=inputs=2:duration=longest:normalize=0[mx];"
else fc+="[$m:a]lowpass=f=3200[mx];"; fi
fc+="[mx]atrim=0:$total,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
ffmpeg -v error -y "${args[@]}" -filter_complex "$fc" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -g 120 -c:a aac -b:a 192k -movflags +faststart "$OUT"
rm -f "${OUT%.mp4}_music.wav"
