#!/bin/bash
# finish.sh SR_VIDEO SOURCE OUT HOOK(0/1) HOOK_START HOOK_DUR
SRV="$1"; SRC="$2"; OUT="$3"; HOOK=$4; HS=$5; HD=$6; T=/tmp/claude-0/s/493200632505/scratchpad/tools
total=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SRV")
python3 -I $T/ambient.py "${OUT%.mp4}_music.wav" $total
V="[0:v]eq=contrast=1.04:saturation=1.10:gamma=1.02,cas=0.25,format=yuv420p[v]"
if [ "$HOOK" = 1 ]; then
 fe=$(printf "%.3f" $(echo "$HD-0.25"|bc))
 ffmpeg -v error -y -i "$SRV" -i "${OUT%.mp4}_music.wav" -ss $HS -t $HD -i "$SRC" -filter_complex "$V;[2:a]asetpts=PTS-STARTPTS,loudnorm=I=-12:TP=-1.5,afade=t=out:st=$fe:d=0.25,aresample=48000,apad[h];[1:a]lowpass=f=3200,volume='if(lt(t,$HD),0.35,1)':eval=frame[mu];[h][mu]amix=inputs=2:duration=longest:normalize=0,atrim=0:$total,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 16 -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -g 120 -c:a aac -b:a 192k -movflags +faststart -shortest "$OUT"
else
 ffmpeg -v error -y -i "$SRV" -i "${OUT%.mp4}_music.wav" -filter_complex "$V;[1:a]lowpass=f=3200,atrim=0:$total,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]" -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 16 -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -g 120 -c:a aac -b:a 192k -movflags +faststart -shortest "$OUT"
fi
rm -f "${OUT%.mp4}_music.wav"
