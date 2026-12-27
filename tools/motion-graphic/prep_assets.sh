#!/bin/bash
# Holt alle Assets für die AusZeit-Komposition nach ./assets (nicht im Repo, da Kundenmaterial).
# usage: bash prep_assets.sh <bildschirmaufnahme.mov>
set -e; cd "$(dirname "$0")"; MOV="$1"; B=https://upward-khaki-quail-11.hostingersite.com
mkdir -p assets/hero assets/wall _site
curl -sL $B/ -o _site/index.html
for p in $(grep -oE '/assets/[^" ?]+\.(webp|png|woff2)' _site/index.html | sort -u); do mkdir -p _site$(dirname $p); curl -s "$B$p" -o "_site$p"; done
O=_site/assets/optimized
cp _site/assets/*.woff2 assets/; cp node_modules/gsap/dist/gsap.min.js assets/
cp $O/{auszeit-restaurant-bar-1254-*,biergarten-neu-4k-1280-*,kueche-4k-1280-*,restaurant-4k-1280-*,auszeit-grillplatte-1448-*,auszeit-biergarten-terrasse-1381-*}.webp assets/
python3 - "$O" <<'PY'
import sys,glob,numpy as np
from PIL import Image,ImageDraw
O=sys.argv[1]
im=np.array(Image.open(glob.glob(O+"/logo-4k-960-*.webp")[0]).convert("RGBA")).astype(float)
r,g,b,a=[im[:,:,i] for i in range(4)]; green=(g-r>25)&(a>10)
def save(al,col,n):
  o=np.zeros(im.shape,np.uint8); o[:,:,:3]=col; o[:,:,3]=al.clip(0,255); Image.fromarray(o).save("assets/"+n)
s=a.copy(); s[green]=0; save(s,(245,241,231),"logo_script.png")
u=a.copy(); u[~green]=0; save(u,(169,198,108),"logo_sub.png")
for n in ["rahmschnitzel","cheeseburger","lammkoteletts","fitness-salat","rumpsteak","dorade"]:
  p=Image.open(glob.glob(O+f"/{n}-overhead-960-*.webp")[0]).convert("RGBA"); z=p.size[0]
  m=Image.new("L",(z*2,z*2),0); ImageDraw.Draw(m).ellipse((z*.04,z*.04,z*1.96,z*1.96),fill=255); p.putalpha(m.resize((z,z),Image.LANCZOS)); p.save(f"assets/plate_{n}.png")
PY
# Desktop-Clip (Hero baut sich auf) + Standbilder für die Bilderwand
ffmpeg -v error -ss 7.9 -t 2.8 -i "$MOV" -vf "fps=60,scale=1600:-1" -q:v 3 assets/hero/h_%03d.jpg -y
i=0; for t in 10.5 13.6 15.2 16.6 18.2 19.6 22.4 24.6 26.6 28.3 30.5 31.5 34.5 36.0 38.2 43.5 45.5; do i=$((i+1)); ffmpeg -v error -ss $t -i "$MOV" -frames:v 1 -vf scale=900:-1 -q:v 3 assets/wall/w_$(printf %02d $i).jpg -y; done
# Mobile-Screenshots (iPhone 14 Pro, 3x): mob_hero = Startseite nach Intro, mob_03..06 = Gerichte-Karussell
echo "Mobile-Screenshots: node mobcap.js (siehe README)"
