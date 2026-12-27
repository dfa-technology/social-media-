#!/bin/bash
cd "$(dirname "$0")"; rm -f part_*.mp4
node render.js video part_0.mp4 60 5 0 6 > log0 2>&1 &
node render.js video part_1.mp4 60 5 6 11.75 > log1 2>&1 &
node render.js video part_2.mp4 60 5 11.75 17 > log2 2>&1 &
node render.js video part_3.mp4 60 5 17 23 > log3 2>&1 &
wait
printf "file part_0.mp4\nfile part_1.mp4\nfile part_2.mp4\nfile part_3.mp4\n" > parts.txt
ffmpeg -y -v error -f concat -safe 0 -i parts.txt -c copy video_noaudio.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 video_noaudio.mp4
