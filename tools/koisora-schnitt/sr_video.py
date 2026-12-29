# KI-Hochskalierung (Real-ESRGAN general x4v3, bf16) fuer eine Schnittliste -> ein Video ohne Ton, 1080x1920, 60 fps
import sys, subprocess, time, torch, numpy as np, torch.nn.functional as F
sys.path.insert(0, sys.argv[1]); from srvgg import load
model_path, src, segs, out, log = sys.argv[2], sys.argv[3], sys.argv[4].split(), sys.argv[5], sys.argv[6]
m = load(model_path).to(memory_format=torch.channels_last); torch.set_num_threads(4)
W, H = 540, 960
enc = subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','60','-i','-',
    '-c:v','libx264','-preset','medium','-crf','12','-pix_fmt','yuv420p', out], stdin=subprocess.PIPE)
total = sum(round((float(s.split(':')[1])-float(s.split(':')[0]))*60) for s in segs); done = 0; t0 = time.time()
for s in segs:
    a, b = map(float, s.split(':')); n = round((b-a)*60)
    dec = subprocess.Popen(['ffmpeg','-v','error','-ss',str(a),'-i',src,'-frames:v',str(n),
        '-vf',f'scale={W}:{H}:flags=area,fps=60','-f','rawvideo','-pix_fmt','rgb24','-'], stdout=subprocess.PIPE)
    last = None
    for i in range(n):
        buf = dec.stdout.read(W*H*3)
        if len(buf) < W*H*3:
            if last is None: break
            enc.stdin.write(last); done += 1; continue
        x = torch.frombuffer(bytearray(buf), dtype=torch.uint8).view(H, W, 3).permute(2,0,1)[None].float().div(255).contiguous(memory_format=torch.channels_last)
        with torch.inference_mode(), torch.autocast('cpu', dtype=torch.bfloat16):
            y = m(x)
        y = F.interpolate(y.float().clamp(0,1), size=(1920,1080), mode='bicubic', antialias=True).clamp(0,1)
        last = (y[0].permute(1,2,0)*255).round().to(torch.uint8).contiguous().numpy().tobytes()
        enc.stdin.write(last); done += 1
        if done % 30 == 0:
            el = time.time()-t0
            open(log,'w').write(f'{done}/{total} Frames, {el/60:.1f} min, Rest ca. {el/done*(total-done)/60:.0f} min\n')
    dec.stdout.close(); dec.wait()
enc.stdin.close(); enc.wait()
open(log,'w').write(f'FERTIG {done}/{total} Frames in {(time.time()-t0)/60:.1f} min\n')
