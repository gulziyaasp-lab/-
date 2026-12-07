// Рилс «Круиз» (озвучка + свои кадры + стоки): node render.js WORK_DIR NPM_DIR MUSIC.mp3 out.mp4 [--preview t1,t2]
// WORK_DIR: bg.mp4 + voice.wav из build_bg.py. Голос без обработки, музыка ~ на 14 дБ тише и приглушается под речь.
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const [WD, NPM, MUSIC, OUT] = process.argv.slice(2), dir = __dirname, FPS = 30;
const prev = process.argv[6] === '--preview' ? process.argv[7].split(',').map(Number) : null;
const BG = path.join(WD, 'bg.mp4'), VOICE = path.join(WD, 'voice.wav');
const DUR = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', BG]).toString());
const tmp = path.join(dir, '.tmp.html');
fs.writeFileSync(tmp, fs.readFileSync(path.join(dir, 'overlay.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)).replace('__DUR__', String(DUR)));
const ff = (...a) => execFileSync('ffmpeg', ['-nostdin', '-y', '-v', 'error', ...a], { stdio: 'inherit' });
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.waitForSelector('body[data-ready]');
  if (prev) {
    for (const t of prev) { await pg.evaluate(t => render(t), t); await pg.screenshot({ path: `${OUT}_ov.png`, omitBackground: true });
      ff('-ss', String(t), '-i', BG, '-i', `${OUT}_ov.png`, '-filter_complex', 'overlay', '-frames:v', '1', `${OUT}_${t}.png`); }
  } else {
    const T = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'leto_')), N = Math.round(DUR * FPS);
    for (let i = 0; i < N; i++) { await pg.evaluate(t => render(t), i / FPS);
      await pg.screenshot({ path: path.join(T, String(i).padStart(5, '0') + '.png'), omitBackground: true }); }
    const mus = path.join(T, 'm.wav'), mix = path.join(T, 'mix.wav');
    if (MUSIC === 'none') {   // без музыки: только голос, без обработки
      ff('-i', VOICE, '-af', 'aresample=48000,pan=stereo|c0=c0|c1=c0', '-c:a', 'pcm_s16le', mix);
    } else {
    ff('-t', String(DUR + 1), '-i', MUSIC, '-af', 'aresample=48000,loudnorm=I=-15:TP=-1.5,aresample=48000', mus);
    ff('-i', VOICE, '-i', mus, '-filter_complex',
      `[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0,asplit[v][sc];[1:a]atrim=0:${DUR},volume=-12dB,afade=t=out:st=${DUR - 1.8}:d=1.8[m];` +
      `[m][sc]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=400[md];[v][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9:level=disabled[a]`,
      '-map', '[a]', '-c:a', 'pcm_s16le', mix);
    }
    ff('-i', BG, '-framerate', String(FPS), '-i', path.join(T, '%05d.png'), '-i', mix,
      '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-r', String(FPS), '-t', String(DUR), '-movflags', '+faststart', OUT);
    fs.rmSync(T, { recursive: true });
  }
  await b.close(); fs.unlinkSync(tmp);
})();
