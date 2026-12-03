// Рилс «Шри-Ланка: 10 советов» без плашек: node render.js NPM_DIR FRAMES_DIR MUSIC.mp3 out.mp4 [--preview t1,t2]
// Музыка Mixkit с начала, -15 LUFS, затухание в конце; «попы» на плашках, мягкий «вжух» на сменах сцен.
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const [NPM, FR, MUSIC, OUT] = process.argv.slice(2), dir = __dirname, FPS = 30, DUR = 27.6;
const prev = process.argv[6] === '--preview' ? process.argv[7].split(',').map(Number) : null;
const tmp = path.join(dir, '.tmp_reel.html');
fs.writeFileSync(tmp, fs.readFileSync(path.join(dir, 'reel.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)).replace('__FRAMES__', 'file://' + path.resolve(FR)));
const ff = (...a) => execFileSync('ffmpeg', ['-nostdin', '-y', '-v', 'error', ...a], { stdio: 'inherit' });
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.waitForSelector('body[data-ready]');
  if (prev) { for (const t of prev) { await pg.evaluate(async t => await render(t), t); await pg.screenshot({ path: `${OUT}_${t}.png` }); } }
  else {
    const { pops, whoosh: wh } = await pg.evaluate(() => window.MARKS);
    const T = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'slr_')), N = DUR * FPS;
    for (let i = 0; i < N; i++) { await pg.evaluate(async t => await render(t), i / FPS);
      await pg.screenshot({ path: path.join(T, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 93 }); }
    const pop = path.join(T, 'pop.wav'), whoosh = path.join(T, 'wh.wav');
    ff('-f', 'lavfi', '-i', "aevalsrc='0.5*sin(2*PI*t*(900-4000*t))*exp(-t*40)':s=48000:d=0.12", pop);
    ff('-f', 'lavfi', '-i', 'anoisesrc=d=0.45:c=pink:r=48000:a=0.5', '-af', 'bandpass=f=1800:w=1500,afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.25', whoosh);
    const ev = [...pops.map(p => [pop, p, 0.22]), ...wh.map(p => [whoosh, p - 0.15, 0.18])];
    const ins = ev.flatMap(e => ['-i', e[0]]);
    const del = ev.map((e, k) => { const ms = Math.max(0, Math.round(e[1] * 1000)); return `[${k + 1}:a]adelay=${ms}|${ms},volume=${e[2]}[e${k}]`; }).join(';');
    // громкость музыки — отдельным шагом (внутри большой цепочки loudnorm обрезает хвост)
    const mus = path.join(T, 'm.wav');
    ff('-t', String(DUR + 1), '-i', MUSIC, '-af', 'aresample=48000,loudnorm=I=-15:TP=-1.5,aresample=48000', mus);
    ff('-i', mus, ...ins, '-filter_complex',
      `[0:a]atrim=0:${DUR},afade=t=out:st=${DUR - 1.8}:d=1.8[m];${del};[m]${ev.map((_, k) => `[e${k}]`).join('')}amix=inputs=${ev.length + 1}:duration=first:normalize=0[a]`,
      '-map', '[a]', '-c:a', 'pcm_s16le', path.join(T, 'a.wav'));
    ff('-framerate', String(FPS), '-i', path.join(T, '%04d.jpg'), '-i', path.join(T, 'a.wav'),
      '-vf', 'noise=alls=2:allf=t,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
      '-t', String(DUR), '-movflags', '+faststart', OUT);
    fs.rmSync(T, { recursive: true });
  }
  await b.close(); fs.unlinkSync(tmp);
})();
