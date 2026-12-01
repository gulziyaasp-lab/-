#!/usr/bin/env python3
"""Собирает anim.html (анимированная версия для рилса) из card.html (статичная картинка)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, 'card.html')).read()
for img, clip in [('31005_0.6', '31005'), ('48812_0.25', '48812'), ('11046_0.25', '11046'), ('1573_0.25', '1573'), ('11165_0.6', '11165')]:
    s = s.replace(f'<img src="img/{img}.jpg">', f'<img data-clip="{clip}">')
s = s.replace('html,body{width:1080px;height:1920px;overflow:hidden}',
              'html,body{width:1080px;height:1920px;overflow:hidden}\n  #stage{position:absolute;inset:0;transform-origin:50% 45%}')
s = s.replace('<div class="blob" style="width:900px', '<div id="stage">\n<div class="blob" style="width:900px', 1)
i = s.index('<script>'); j = s.index('</script>') + len('</script>')
script = r'''</div>
<script>
// Анимация по времени: render(t). Кадры видео в карточках — FRAMES/<clip>/NNNN.jpg
const FRAMES = '__FRAMES__', FPS = 30;
const clamp = (x,a=0,b=1) => Math.max(a, Math.min(b, x)), ease = x => 1 - Math.pow(1 - clamp(x), 3);
const back = x => { x = clamp(x); const c = 1.5; return 1 + (c+1)*Math.pow(x-1,3) + c*Math.pow(x-1,2); };
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
// появление «из размытия»: масштаб 1.25→1, blur 18→0
function blurIn(e, t, t0, dur = .32) { const p = (t - t0) / dur;
  e.style.opacity = clamp(p * 1.6); e.style.transform = `scale(${1.25 - .25*ease(p)})`; e.style.filter = p < 1 ? `blur(${(1-clamp(p))*18}px)` : 'none'; }
// «шлепок» плашки: 0.6→1 с перелётом, наклон −3°
function slap(e, t, t0, extra = 1) { const p = (t - t0) / .22; e.style.opacity = clamp(p * 2); e.style.transform = `rotate(-3deg) scale(${(.6 + .4*back(p)) * extra})`; }
const ROWS_AT = [0, 1, 2, 3, 4].map(i => 1.75 + i * 1.15);
window.render = async t => {
  $('#stage').style.transform = `scale(${1 + .025 * t / 14})`;
  // шапка
  blurIn($('.kick'), t, .15);
  const h = $('h1'); if (!h.dataset.split) { const [l1, l2] = h.innerHTML.split('<br>'); h.innerHTML = `<div class="hl">${l1}</div><div class="hl">${l2}</div>`; h.dataset.split = 1; }
  $$('.hl').forEach((e, i) => blurIn(e, t, .35 + i * .3, .4));
  slap($('header .pill'), t, 1.15);
  // строки: карточка влетает сбоку, затем возраст, причина, страны
  const loads = [];
  $$('.row').forEach((r, i) => {
    const t0 = ROWS_AT[i], side = r.classList.contains('l') ? -1 : 1, ph = r.querySelector('.ph');
    const p = back((t - t0) / .55), q = clamp((t - t0) / .25);
    ph.style.opacity = q; ph.style.filter = q < 1 ? `blur(${(1-q)*12}px)` : 'none';
    ph.style.transform = `translateX(${side * (1 - clamp(p)) * 520}px) rotate(${(side < 0 ? -4 : 4) + side * (1 - clamp(p)) * 18}deg) scale(${.9 + .1*clamp(p)})`;
    blurIn(r.querySelector('.age'), t, t0 + .15);
    slap(r.querySelector('.why'), t, t0 + .38);
    const w = r.querySelector('.where'), pw = (t - t0 - .52) / .3;
    w.style.opacity = clamp(pw * 1.6); w.style.transform = `translateY(${(1 - ease(pw)) * 24}px)`;
    // видео в карточке играет с момента появления
    const img = r.querySelector('img'), f = Math.min(449, Math.max(1, Math.floor((t - t0 + .2) * FPS) + 1));
    const src = `${FRAMES}/${img.dataset.clip}/${String(f).padStart(4, '0')}.jpg`;
    if (img.dataset.src !== src) { img.dataset.src = src; img.src = src; loads.push(img.decode().catch(() => {})); }
  });
  // финал: вопрос + пульсирующая плашка
  const tf = ROWS_AT[4] + .9;
  blurIn($('footer .s'), t, tf);
  const pulse = 1 + .035 * Math.sin((t - tf - .6) * 5.5) * clamp(t - tf - .6);
  slap($('footer .pill'), t, tf + .35, pulse);
  await Promise.all(loads);
};
window.POPS = [1.15, ...ROWS_AT, ...ROWS_AT.map(x => x + .38), ROWS_AT[4] + 1.25];
document.fonts.ready.then(() => { $$('.where').forEach(w => { const max = w.parentElement.clientWidth - 70;
  if (w.scrollWidth > max) w.style.fontSize = (40 * max / w.scrollWidth) + 'px'; }); render(0).then(() => document.body.dataset.ready = 1); });
</script>'''
s = s[:i] + script + s[j:]
open(os.path.join(HERE, 'anim.html'), 'w').write(s)
print('anim.html готов')
