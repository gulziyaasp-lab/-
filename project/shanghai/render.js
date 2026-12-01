// Финальная сборка: bg.mp4 (видеоряд) + overlay.html (титры) + голос без обработки + музыка.
// node render.js WORK_DIR NPM_DIR MUSIC.mp3 out.mp4 [--preview t1,t2,...]
// WORK_DIR — где лежат bg.mp4 и voice.wav (их делает build_bg.py)
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const [WD, NPM, MUSIC, OUT] = process.argv.slice(2), dir = __dirname, FPS = 30;
const prev = process.argv[6] === '--preview' ? process.argv[7].split(',').map(Number) : null;
const BG = path.join(WD, 'bg.mp4'), VOICE = path.join(WD, 'voice.wav');
const DUR = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', BG]).toString());
const MUSIC_GAIN = -22.6;   // трек ~-10.4 LUFS -> ~-33 LUFS, голос (-18.9 LUFS) не трогаем
const html = fs.readFileSync(path.join(dir, 'overlay.html'), 'utf8').replaceAll('__NPM__', 'file://' + path.resolve(NPM)).replaceAll('__DIR__', 'file://' + dir)
  .replace('__EDIT__', fs.readFileSync(path.join(dir, 'edit.json'), 'utf8')).replace('__CARDS__', 'file://' + path.resolve(WD, 'cards')).replace('__DUR__', String(DUR));
const tmp = path.join(dir, '.overlay_tmp.html'); fs.writeFileSync(tmp, html);
const ff = (...a) => execFileSync('ffmpeg', ['-nostdin', '-y', '-v', 'error', ...a], { stdio: 'inherit' });
(async () => {
  const b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + tmp); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
  if (prev) {
    for (const t of prev) { await pg.evaluate(async t => await render(t), t); await pg.screenshot({ path: `${OUT}_ov.png`, omitBackground: true });
      ff('-ss', String(t), '-i', BG, '-i', `${OUT}_ov.png`, '-filter_complex', 'overlay', '-frames:v', '1', `${OUT}_${t}.png`); }
  } else {
    const FR = fs.mkdtempSync(path.join(process.env.TMPDIR || os.tmpdir(), 'ov_')), N = Math.round(DUR * FPS);
    for (let i = 0; i < N; i++) { await pg.evaluate(async t => await render(t), i / FPS);
      await pg.screenshot({ path: path.join(FR, String(i).padStart(5, '0') + '.png'), omitBackground: true });
      if (i % 300 === 0) console.log(`кадр ${i}/${N}`); }
    const mix = path.join(FR, 'mix.wav');
    ff('-i', VOICE, '-i', MUSIC, '-filter_complex',
      `[1:a]aresample=48000,atrim=0:${DUR},volume=${MUSIC_GAIN}dB,afade=t=in:d=0.6,afade=t=out:st=${DUR - 2.2}:d=2.2[m];[0:a]aresample=48000,pan=stereo|c0=c0|c1=c0[v];[v][m]amix=inputs=2:duration=first:normalize=0[a]`,
      '-map', '[a]', '-c:a', 'pcm_s16le', mix);
    ff('-i', BG, '-framerate', String(FPS), '-i', path.join(FR, '%05d.png'), '-i', mix,
      '-filter_complex', '[0:v][1:v]overlay=format=auto,noise=alls=3:allf=t,format=yuv420p[v]', '-map', '[v]', '-map', '2:a',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-r', String(FPS), '-t', String(DUR), '-movflags', '+faststart', OUT);
    fs.rmSync(FR, { recursive: true });
  }
  await b.close(); fs.unlinkSync(tmp);
})();
