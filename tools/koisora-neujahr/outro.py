import numpy as np, sys
from PIL import Image, ImageFilter, ImageDraw, ImageFont, ImageChops
W,H,FPS=1080,1920,60; N=int(4.6*FPS)
last=Image.open('last.png').convert('RGB').resize((W,H))
logo=Image.open('logo_cut.png'); LW=860; logo=logo.resize((LW,int(logo.height*LW/logo.width)),Image.LANCZOS)
lm=np.asarray(logo.getchannel('A'),np.float32)/255
F='ku/fonts/Montserrat[wght].ttf'
def font(sz,w): f=ImageFont.truetype(F,sz); f.set_variation_by_axes([w]); return f
def tracked(text,f,track,fill):
    ws=[f.getlength(c) for c in text]; tw=int(sum(ws)+track*(len(text)-1))+4
    asc,desc=f.getmetrics(); im=Image.new('RGBA',(tw+40,asc+desc+40),(0,0,0,0)); d=ImageDraw.Draw(im); x=20
    for c,w in zip(text,ws): d.text((x,20),c,font=f,fill=fill); x+=w+track
    sh=Image.new('RGBA',im.size,(0,0,0,0)); sh.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v:int(v*.7)))
    return Image.alpha_composite(sh,im)
t1=tracked('KOISORA WIESBADEN',font(54,700),10,(255,255,255,255))
t2=tracked('Taunusstraße 27–29',font(38,500),3,(235,235,235,255))
ease=lambda t:1-(1-min(max(t,0),1))**3
cy=int(H*0.43)
bgcache={}
for n in range(N):
    t=n/FPS
    # Hintergrund: letztes Bild wird weich unscharf und dunkler
    k=ease(t/0.6); r=int(round(42*k))
    if r not in bgcache:
        b=last.filter(ImageFilter.GaussianBlur(r)) if r else last
        bgcache[r]=b
    bg=np.asarray(bgcache[r],np.float32)*(1-0.55*k)
    fr=Image.fromarray(bg.clip(0,255).astype(np.uint8)).convert('RGBA')
    # Logo: schwebt ein (Skalierung 1.10 -> 1.0, unscharf -> scharf)
    u=(t-0.35)/0.75
    if u>0:
        e=ease(u); s=1.10-0.10*e; bl=int(round(18*(1-e)))
        L=logo.resize((int(LW*s),int(logo.height*s)),Image.LANCZOS)
        if bl: L=L.filter(ImageFilter.GaussianBlur(bl))
        # weicher Schein hinter dem Logo
        glow=Image.new('RGBA',L.size,(255,240,215,0)); glow.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(30)).point(lambda v:int(v*0.35*e)))
        if e<1: L.putalpha(L.getchannel('A').point(lambda v:int(v*min(1,0.15+u*1.6))))
        # Glanzstreifen
        g=(t-1.35)/0.7
        if 0<=g<=1:
            a=np.asarray(L.getchannel('A'),np.float32)/255; h,w=a.shape; yy,xx=np.mgrid[0:h,0:w]
            c=-0.25*(w+h)+g*1.5*(w+h); band=np.exp(-((xx+(yy-h/2)*0.5-c)/(0.07*(w+h)))**2)
            sw=Image.new('RGBA',L.size,(255,255,255,0)); sw.putalpha(Image.fromarray((band*a*150).astype(np.uint8)))
            L=Image.alpha_composite(L,sw)
        x=(W-L.width)//2; y=cy-L.height//2
        pad=Image.new('RGBA',(W,H),(0,0,0,0)); pad.alpha_composite(glow,(x,y)); fr=Image.alpha_composite(fr,pad); fr.alpha_composite(L,(x,y))
    # sanfter Lichtblitz beim Landen
    f=(t-1.05)/0.35
    if 0<=f<=1:
        fl=(np.sin(np.pi*min(1,f*2))**2 if f<0.5 else (1-f)/0.5*1.0)*0.22
        arr=np.asarray(fr,np.float32); arr[...,:3]=arr[...,:3]+(255-arr[...,:3])*fl; fr=Image.fromarray(arr.astype(np.uint8),'RGBA')
    # Schrift
    for img,ts,yy in ((t1,1.45,cy+int(logo.height*0.5)+70),(t2,1.75,cy+int(logo.height*0.5)+150)):
        v=(t-ts)/0.5
        if v>0:
            e=ease(v); im=img.copy(); im.putalpha(im.getchannel('A').point(lambda q:int(q*e)))
            fr.alpha_composite(im,((W-img.width)//2,int(yy+30*(1-e))))
    fr.convert('RGB').save(f'outro/o_{n:04d}.png')
print(N)
