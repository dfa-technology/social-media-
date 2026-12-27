#!/bin/bash
cd "$(dirname "$0")"
node render.js video w_0.mp4 60 10 0 7.2 > lw0 2>&1 &
node render.js video w_1.mp4 60 10 7.2 14.4 > lw1 2>&1 &
node render.js video w_2.mp4 60 10 14.4 21.6 > lw2 2>&1 &
node render.js video w_3.mp4 60 10 21.6 28.6 > lw3 2>&1 &
wait
printf "file w_0.mp4\nfile w_1.mp4\nfile w_2.mp4\nfile w_3.mp4\n" > parts9.txt
ffmpeg -y -v error -f concat -safe 0 -i parts9.txt -c copy video9_noaudio.mp4
ffprobe -v error -count_frames -show_entries stream=nb_read_frames -of csv=p=0 video9_noaudio.mp4
