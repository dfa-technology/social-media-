// usage: node render.js stills t1,t2,... outdir   |   node render.js video out.mp4 [fps] [sub] [from] [to]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
(async () => {
  const mode = process.argv[2];
  const b = await chromium.launch({ args: ['--disable-web-security', '--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await p.goto('file://' + path.resolve(__dirname, 'index.html'));
  await p.evaluate(() => window.__ready);
  await p.waitForTimeout(500);
  if (mode === 'stills') {
    const ts = process.argv[3].split(',').map(Number), out = process.argv[4];
    for (const t of ts) { await p.evaluate(t => window.__seek(t), t); await p.screenshot({ path: `${out}/s_${t.toFixed(2)}.jpg`, type: 'jpeg', quality: 85 }); }
  } else {
    const out = process.argv[3], fps = +(process.argv[4] || 60), sub = +(process.argv[5] || 3);
    const dur = await p.evaluate(() => window.DURATION);
    const from = +(process.argv[6] || 0), to = +(process.argv[7] || dur);
    const sharp = require('sharp'); const cdp = await p.context().newCDPSession(p);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', String(fps), '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const F0 = Math.round(from * fps), F1 = Math.round(to * fps), N = F1 - F0, shutter = 0.5;
    const FAST = await p.evaluate(() => window.FAST || []);
    const acc = new Float32Array(1080 * 1920 * 3), buf = Buffer.alloc(1080 * 1920 * 3);
    for (let f = 0; f < N; f++) {
      acc.fill(0);
      const T = (F0 + f) / fps; const ns = FAST.some(([a, b]) => T >= a && T <= b) ? sub : 1;
      for (let s = 0; s < ns; s++) {
        const t = (F0 + f + (ns > 1 ? (s / (ns - 1) - 0.5) * shutter : 0)) / fps;
        await p.evaluate(t => window.__seek(Math.max(0, t)), t);
        const { data: b64 } = await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 95, optimizeForSpeed: true }); const png = Buffer.from(b64, 'base64');
        const { data } = await sharp(png).removeAlpha().raw().toBuffer({ resolveWithObject: true });
        for (let i = 0; i < data.length; i++) acc[i] += data[i];
      }
      for (let i = 0; i < buf.length; i++) buf[i] = Math.round(acc[i] / ns);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 60 === 0) console.log(`frame ${f}/${N}`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  await b.close();
})();
