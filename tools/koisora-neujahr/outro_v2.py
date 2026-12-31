import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
W,H,FPS=1080,1920,60; N=int(2.9*FPS); SS=2
last=Image.open('last.png').convert('RGB')
logo=Image.open('../logo_cut.png'); LW=760; logo=logo.resize((LW,int(logo.height*LW/logo.width)),Image.LANCZOS)
F='../ku/fonts/Montserrat[wght].ttf'
def font(sz,w): f=ImageFont.truetype(F,sz*SS); f.set_variation_by_axes([w]); return f
def text_img(text,f,track,col):
    ws=[f.getlength(c) for c in text]; tw=int(sum(ws)+track*SS*(len(text)-1)); asc,desc=f.getmetrics()
    im=Image.new('RGBA',(tw+20*SS,asc+desc+20*SS),(0,0,0,0)); d=ImageDraw.Draw(im); x=10*SS
    for c,w in zip(text,ws): d.text((x,10*SS),c,font=f,fill=col); x+=w+track*SS
    im=im.resize((im.width//SS,im.height//SS),Image.LANCZOS)
    sh=Image.new('RGBA',im.size,(0,0,0,0)); sh.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(3)).point(lambda v:int(v*.55)))
    out=Image.new('RGBA',im.size,(0,0,0,0)); out.alpha_composite(sh,(0,2)); out.alpha_composite(im); return out
T1=text_img('KOISORA  ·  WIESBADEN',font(42,640),9,(246,242,234,255))
T2=text_img('Taunusstraße 27–29',font(34,480),2,(226,220,208,255))
ease=lambda t:1-(1-min(max(t,0),1))**3
# Hintergrund: stark unscharf, dunkel, Vignette
yy,xx=np.mgrid[0:H,0:W]; vig=1-0.55*(((xx-W/2)/(W*0.75))**2+((yy-H*0.45)/(H*0.6))**2); vig=np.clip(vig,0.35,1)[...,None]
blurs={}
cy=int(H*0.44); lh=logo.height
for n in range(N):
    t=n/FPS; k=ease(t/0.45); r=int(round(48*k))
    if r not in blurs: blurs[r]=np.asarray(last.filter(ImageFilter.GaussianBlur(r)) if r else last,np.float32)
    bg=blurs[r]*(1-k*(1-0.38*vig))
    fr=Image.fromarray(bg.clip(0,255).astype(np.uint8)).convert('RGBA')
    u=(t-0.18)/0.6
    if u>0:
        e=ease(u); s=1.08-0.08*e; bl=int(round(14*(1-e)))
        L=logo.resize((int(LW*s),int(lh*s)),Image.LANCZOS)
        Lp=Image.new('RGBA',(L.width+160,L.height+160),(0,0,0,0)); Lp.alpha_composite(L,(80,80)); L=Lp
        if bl: L=L.filter(ImageFilter.GaussianBlur(bl))
        al=min(1,0.1+u*1.5)
        glow=Image.new('RGBA',L.size,(255,236,205,0)); glow.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(34)).point(lambda v:int(v*0.30*e)))
        g=(t-0.95)/0.6
        if 0<=g<=1:
            a=np.asarray(L.getchannel('A'),np.float32)/255; h,w=a.shape; Y,X=np.mgrid[0:h,0:w]
            c=-0.25*(w+h)+g*1.5*(w+h); band=np.exp(-((X+(Y-h/2)*0.5-c)/(0.06*(w+h)))**2)
            sw=Image.new('RGBA',L.size,(255,255,255,0)); sw.putalpha(Image.fromarray((band*a*140).astype(np.uint8))); L=Image.alpha_composite(L,sw)
        if al<1: L.putalpha(L.getchannel('A').point(lambda v:int(v*al)))
        x=(W-L.width)//2; y=cy-L.height//2
        lay=Image.new('RGBA',(W,H),(0,0,0,0)); lay.alpha_composite(glow,(x,y)); lay.alpha_composite(L,(x,y)); fr=Image.alpha_composite(fr,lay)
    # Linie waechst aus der Mitte
    yl=cy+lh//2+62; v=ease((t-0.85)/0.45)
    if v>0:
        d=ImageDraw.Draw(fr); half=int(90*v); d.rectangle([W//2-half,yl,W//2+half,yl+1],fill=(240,232,215,int(170*v)))
    for img,ts,yb in ((T1,1.0,yl+26),(T2,1.22,yl+86)):
        v=ease((t-ts)/0.4)
        if v>0:
            im=img.copy(); im.putalpha(im.getchannel('A').point(lambda q:int(q*v))); fr.alpha_composite(im,((W-img.width)//2,int(yb+16*(1-v))))
    fr.convert('RGB').save(f'ou/o_{n:04d}.png')
print(N)
