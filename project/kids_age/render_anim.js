// Рилс из anim.html: node render_anim.js NPM_DIR FRAMES_DIR MUSIC.mp3 out.mp4 [--preview t1,t2]
// Музыка: трек Mixkit с 0.21 с (без тишины в начале), -14 LUFS, затухание в конце; мягкие «попы» на появлении элементов.
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const [NPM, FR, MUSIC, OUT] = process.argv.slice(2), dir = __dirname, FPS = 30, DUR = 14;
const prev = process.argv[6] === '--preview' ? process.argv[7].split(',').map(Number) : null;
const tmp = path.join(dir, '.tmp.html');
fs.writeFileSync(tmp, fs.readFileSync(path.join(dir, 'anim.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)).replace('__FRAMES__', 'file://' + path.resolve(FR)));
const ff = (...a) => execFileSync('ffmpeg', ['-nostdin', '-y', '-v', 'error', ...a], { stdio: 'inherit' });
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.waitForSelector('body[data-ready]');
  if (prev) { for (const t of prev) { await pg.evaluate(async t => await render(t), t); await pg.screenshot({ path: `${OUT}_${t}.png` }); } }
  else {
    const pops = await pg.evaluate(() => window.POPS);
    const T = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'kids_')), N = DUR * FPS;
    for (let i = 0; i < N; i++) { await pg.evaluate(async t => await render(t), i / FPS);
      await pg.screenshot({ path: path.join(T, String(i).padStart(4, '0') + '.jpg'), type: 'jpeg', quality: 93 }); }
    // «поп»: короткий синус 900→500 Гц с быстрым затуханием, тихо
    const pop = path.join(T, 'pop.wav');
    ff('-f', 'lavfi', '-i', "aevalsrc='0.5*sin(2*PI*t*(900-4000*t))*exp(-t*40)':s=48000:d=0.12", pop);
    const ins = pops.flatMap(() => ['-i', pop]);
    const del = pops.map((p, k) => `[${k + 1}:a]adelay=${Math.round(p * 1000)}|${Math.round(p * 1000)},volume=0.22[p${k}]`).join(';');
    const mix = pops.map((_, k) => `[p${k}]`).join('');
    ff('-ss', '0.21', '-i', MUSIC, ...ins, '-filter_complex',
      `[0:a]atrim=0:${DUR},aresample=48000,loudnorm=I=-15:TP=-1.5,afade=t=out:st=${DUR - 1.6}:d=1.6[m];${del};[m]${mix}amix=inputs=${pops.length + 1}:duration=first:normalize=0[a]`,
      '-map', '[a]', '-c:a', 'pcm_s16le', path.join(T, 'a.wav'));
    ff('-framerate', String(FPS), '-i', path.join(T, '%04d.jpg'), '-i', path.join(T, 'a.wav'),
      '-vf', 'noise=alls=2:allf=t,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
      '-t', String(DUR), '-movflags', '+faststart', OUT);
    fs.rmSync(T, { recursive: true });
  }
  await b.close(); fs.unlinkSync(tmp);
})();
