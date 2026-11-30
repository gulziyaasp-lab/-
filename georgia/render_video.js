// Сборка рилса: фон из стоков (bg.mp4) + слой титров (overlay.html) + озвучка и музыка.
// node render_video.js BG.mp4 NPM_DIR out.mp4 [--preview t1,t2]
const { chromium } = require('playwright');
process.env.TMPDIR = process.env.TMPDIR || '';
const fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const [BG, NPM, OUT] = process.argv.slice(2), dir = __dirname, FPS = 30;
const prev = process.argv[5] === '--preview' ? process.argv[6].split(',').map(Number) : null;
const CUTS = [6.35, 15.0, 19.0, 21.5, 26.2, 37.0, 47.0, 52.85];
const tim = JSON.parse(fs.readFileSync(path.join(dir, 'timings.json')));
const html = fs.readFileSync(path.join(dir, 'overlay.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM))
  .replace('__SCRIPT__', fs.readFileSync(path.join(dir, 'script.json'), 'utf8')).replace('__TIMINGS__', JSON.stringify(tim))
  .replace('__WORLD__', fs.readFileSync(path.join(NPM, 'world-atlas-2.0.2/package/countries-50m.json'), 'utf8')).replace('__CUTS__', JSON.stringify(CUTS))
  .replace('__SUBS__', process.env.SUBS === '0' ? 'false' : 'true');   // SUBS=0 — без субтитров
const tmp = path.join(dir, '.overlay_tmp.html'); fs.writeFileSync(tmp, html);
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
  if (prev) {
    for (const t of prev) {
      await pg.evaluate(t => render(t), t); await pg.screenshot({ path: `${OUT}_ov.png`, omitBackground: true });
      execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(t), '-i', BG, '-i', `${OUT}_ov.png`, '-filter_complex', 'overlay', '-frames:v', '1', `${OUT}_${t}.png`]);
    }
  } else {
    const FR = fs.mkdtempSync(path.join(require('os').tmpdir(), 'ov_')), N = Math.round(tim.duration * FPS);
    for (let i = 0; i < N; i++) {
      await pg.evaluate(t => render(t), i / FPS);
      await pg.screenshot({ path: path.join(FR, String(i).padStart(5, '0') + '.png'), omitBackground: true });
      if (i % 300 === 0) console.log(`кадр ${i}/${N}`);
    }
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', BG, '-framerate', String(FPS), '-i', path.join(FR, '%05d.png'),
      '-i', path.join(dir, 'mix.wav'),   // сначала ./mix_audio.sh
      '-filter_complex', '[0:v][1:v]overlay=format=auto,format=yuv420p[v]',
      '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-c:a', 'aac', '-b:a', '192k',
      '-r', String(FPS), '-t', String(tim.duration), '-movflags', '+faststart', OUT], { stdio: 'inherit' });
    fs.rmSync(FR, { recursive: true });
  }
  await b.close(); fs.unlinkSync(tmp);
})();
