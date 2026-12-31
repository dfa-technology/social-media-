# Animierte Uebergaenge: T1 Zoom-Punch mit Zoom-Unschaerfe, T2 Whip-Pan mit Bewegungsunschaerfe
import subprocess, numpy as np, cv2, sys
W, H, N = 1080, 1920, 30
def frames(path, a, b):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'select=between(n\\,{a}\\,{b - 1})', '-vsync', '0', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, H, W, 3)
def writer(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-pix_fmt', 'yuv420p', path], stdin=subprocess.PIPE)
def scale_c(img, s):
    M = np.float32([[s, 0, W / 2 * (1 - s)], [0, s, H / 2 * (1 - s)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def zoomblur(img, s, amt, k=10):
    acc = np.zeros((H, W, 3), np.float32)
    for j in range(k): acc += scale_c(img, s * (1 + amt * j / (k - 1)))
    return acc / k
ease = lambda x: 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def t1(A, B, out):
    w = writer(out)
    for i in range(N):
        p = (i + .5) / N
        if p < .5: q = p / .5; s = 1 + .45 * q ** 2; fa = zoomblur(A[i].astype(np.float32), s, .10 * q)
        else: fa = None
        if p > .4:
            q = (p - .4) / .6; s = 1.45 - .45 * (1 - (1 - q) ** 3); fb = zoomblur(B[i].astype(np.float32), s, .10 * (1 - q) ** 2)
        else: fb = None
        if fa is None: f = fb
        elif fb is None: f = fa
        else: m = (p - .4) / .1; f = fa * (1 - m) + fb * m
        # leichtes Aufhellen in der Mitte
        f = f * (1 + .10 * np.exp(-((p - .5) / .12) ** 2))
        w.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    w.stdin.close(); w.wait()
def t2(A, B, out):
    w = writer(out); prev = 0
    for i in range(N):
        p = (i + .5) / N; u = ease(p); v = abs(u - ease(max(p - 1 / N, 0))) * W
        canvas = np.zeros((H, 2 * W, 3), np.uint8); canvas[:, :W] = A[i]; canvas[:, W:] = B[i]
        x = int(round(u * W)); f = canvas[:, x:x + W].astype(np.float32)
        k = int(v * 1.1) | 1
        if k > 1: f = cv2.blur(f, (k, 1))
        s = 1 + .06 * np.sin(np.pi * p); f = scale_c(f, s)
        w.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    w.stdin.close(); w.wait()
t1(frames('v6/k1.mp4', 209, 239), frames('v6/k2.mp4', 0, 30), 'v6/T1.mp4')
t2(frames('v6/k2.mp4', 267, 297), frames('v6/k3.mp4', 0, 30), 'v6/T2.mp4')
print('ok')
