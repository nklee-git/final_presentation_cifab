/* nk-phone-mockup — CSS 3D 휴대폰 목업 엔진 (의존성 없음)

   <div class="ph" data-angle="hero" data-finish="silver" data-motion="float" data-every="2600" data-change="slide">
     <img src="a.webp"> <img src="b.webp"> <video src="c.mp4" muted loop playsinline></video>
     <i class="ph-tap" style="--x:50;--y:80"></i>
   </div>

   data-angle   각도 프리셋 이름 또는 "rx ry rz" (deg)            → PRESETS 참고
   data-from    처음 보일 때 이 각도에서 data-angle 로 들어옴 (예: rise, drop, spinin)
   data-seq     "front 1.8, hero 1.8, iso 2.2"  각도를 차례로 돌며 반복 (초)
   data-tilt    마우스를 따라 기울기 (값 = 최대 각도, 기본 14)
   data-scroll  "iso>front"  스크롤 위치에 따라 두 각도 사이를 움직임
   data-step-angles "hero, hero-r, top"  발표 단계(→ 키)마다 각도를 바꿈 (nk-web-deck 장면 안)
   data-motion  float · swing · spin · breathe (CSS, 여러 개 공백으로)
   data-every   화면 자동 전환 간격(ms) / data-change slide·push·zoom·fade
   화면에 data-only="0,1" 이 있으면 발표 단계(nk-web-deck)가 화면을 바꾼다.
   .scr.long (또는 img[data-long]) 은 긴 화면을 천천히 스크롤.

   구성: .ph-stage 안의 .ph-note[data-for="#폰id"][data-point="x y"] → 화면의 그 지점까지 지시선
   사진 목업: <div class="ph-photo" data-quad="x1 y1 x2 y2 x3 y3 x4 y4"><img class="bg" src="hand.png"><img src="screen.webp"></div>
             (꼭짓점은 사진 대비 0~1, 순서: 왼위 → 오른위 → 오른아래 → 왼아래. tools/corner-picker.html 로 찍는다) */
(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // [rx, ry, rz, tx%, ty%, scale]
  const PRESETS = {
    front: [0, 0, 0], tilt: [0, 0, -8], 'tilt-r': [0, 0, 8],
    hero: [4, -24, 2], 'hero-r': [4, 24, -2],
    iso: [52, 0, 30], 'iso-l': [52, 0, -30],
    lay: [58, 0, 0], top: [34, 0, 0],
    'float-l': [38, 14, 34], 'float-r': [-8, -30, 14], 'float-c': [10, -10, -6],
    side: [0, -74, 0], 'side-r': [0, 74, 0], back: [0, 180, 0], 'back-hero': [4, 152, -2],
    rise: [64, 0, 0, 0, 34, .9], drop: [-40, 0, 0, 0, -30, .9], spinin: [0, -120, -10, 0, 8, .85], far: [10, -30, 0, 0, 6, .7],
  };
  const parse = v => {
    if (!v) return [0, 0, 0, 0, 0, 1];
    const p = PRESETS[v.trim()] || v.trim().split(/[\s,]+/).map(Number);
    return [p[0] || 0, p[1] || 0, p[2] || 0, p[3] || 0, p[4] || 0, p[5] ?? 1];
  };

  function apply(el, a, dur) {
    const [rx, ry, rz, tx, ty, sc] = a, s = el.style;
    if (dur != null) s.setProperty('--dur', dur + 's');
    s.setProperty('--rx', rx + 'deg'); s.setProperty('--ry', ry + 'deg'); s.setProperty('--rz', rz + 'deg');
    s.setProperty('--tx', tx + '%'); s.setProperty('--ty', ty + '%'); s.setProperty('--sc', sc);
    // 유리 반사 위치
    s.setProperty('--gx', (50 + ry * 1.3 - rz * .9 + rx * .35).toFixed(1));
    // 바닥 그림자: 누울수록(rx) 넓고 위로, 돌수록(ry) 옆으로
    const lay = Math.max(0, Math.min(1, Math.abs(rx) / 60)), turn = Math.max(-1, Math.min(1, Math.sin(ry * Math.PI / 180)));
    s.setProperty('--shx', (turn * -18 + Math.sin(rz * Math.PI / 180) * -30).toFixed(1) + '%');
    s.setProperty('--shy', (-lay * 260 + ty * 2).toFixed(1) + '%');
    s.setProperty('--shs', (1 + lay * .25 - Math.abs(turn) * .25).toFixed(2));
    s.setProperty('--shv', (1 + lay * 5.5).toFixed(2));
    s.setProperty('--sho', (.42 - lay * .12).toFixed(2));
    el._a = a;
  }
  const lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);

  function mount(el) {
    if (el._ph) return; el._ph = true;
    const kids = [...el.children];
    const screens = kids.filter(k => k.matches('img, video, picture, .scr, iframe') && !k.classList.contains('ph-tap'));
    const taps = kids.filter(k => k.classList.contains('ph-tap'));
    const N = 18;
    el.innerHTML = `<div class="ph-motion"><div class="ph-body">
      ${Array.from({ length: N }, (_, i) => `<i class="ph-slice" style="--k:${(i / (N - 1)).toFixed(3)}"></i>`).join('')}
      <i class="ph-btn" style="--top:.17;--len:.045"></i><i class="ph-btn" style="--top:.25;--len:.075"></i><i class="ph-btn" style="--top:.345;--len:.075"></i>
      <i class="ph-btn r" style="--top:.27;--len:.11"></i>
      <div class="ph-back"><div class="ph-cam"><i></i><i></i><i></i></div></div>
      <div class="ph-front"><div class="ph-bezel"><div class="ph-screen"><i class="ph-island"></i><i class="ph-glare"></i></div></div></div>
    </div></div><i class="ph-shadow"></i>`;
    const scr = el.querySelector('.ph-screen');
    screens.forEach((s, i) => {
      s.classList.add('scr');
      if (s.hasAttribute('data-long')) s.classList.add('long');
      if (s.tagName === 'IMG') s.alt = s.alt || '';
      scr.insertBefore(s, scr.querySelector('.ph-island'));
    });
    taps.forEach(t => scr.appendChild(t));
    const steered = screens.some(s => s.hasAttribute('data-only'));
    if (!steered) {
      screens[0]?.classList.add('on');
      taps.forEach(t => { if (!t.hasAttribute('data-screen') || t.dataset.screen === '0') t.classList.add('on'); });
    }
    screens.forEach(s => { if (s.tagName === 'VIDEO') { s.muted = true; s.playsInline = true; s.loop = true; s.play?.().catch(() => {}); } });

    // 처음 각도
    el.classList.add('no-anim');
    apply(el, parse(el.dataset.from || el.dataset.angle || (el.dataset.seq || '').split(',')[0].trim().split(/\s+/)[0]));
    void el.offsetWidth; el.classList.remove('no-anim');

    // 화면 자동 전환
    if (el.dataset.every && screens.length > 1 && !steered) {
      let i = 0;
      setInterval(() => {
        if (!el._visible) return;
        screens[i].classList.remove('on'); i = (i + 1) % screens.length; screens[i].classList.add('on');
        taps.forEach(t => t.classList.toggle('on', (t.dataset.screen || '0') === String(i)));
      }, +el.dataset.every);
    }
    io.observe(el);
    if (el.dataset.tilt != null) tilt(el);
    if (el.dataset.scroll) scrollers.push(el);
    // 발표 단계마다 각도 바꾸기 (nk-web-deck: 장면의 data-curstep 을 따라감)
    const scene = el.closest('.scene');
    if (el.dataset.stepAngles && scene) {
      const list = el.dataset.stepAngles.split(',').map(s => s.trim());
      new MutationObserver(() => {
        const a = list[Math.min(+(scene.dataset.curstep || 0), list.length - 1)];
        if (a && a !== el.dataset.angle) { el.dataset.angle = a; apply(el, parse(a), +(el.dataset.stepDur || 1.2)); }
      }).observe(scene, { attributes: true, attributeFilter: ['data-curstep'] });
    }
  }

  // 보일 때: 들어오기(from) · 순서(seq)
  const io = new IntersectionObserver(es => es.forEach(e => {
    const el = e.target; el._visible = e.isIntersecting;
    if (!e.isIntersecting) {
      if (el.dataset.from && el.dataset.replay != null) { el.classList.add('no-anim'); apply(el, parse(el.dataset.from)); void el.offsetWidth; el.classList.remove('no-anim'); }
      clearTimeout(el._seqT); return;
    }
    if (el.dataset.from) setTimeout(() => apply(el, parse(el.dataset.angle), el.dataset.dur || 1.4), +(el.dataset.delay || 150));
    if (el.dataset.seq && !reduced) runSeq(el, 0);
  }), { threshold: .25 });

  function runSeq(el, i) {
    const steps = el.dataset.seq.split(',').map(s => s.trim().split(/\s+/)).map(([n, t]) => [n, +(t || 2)]);
    const [name, t] = steps[i % steps.length];
    apply(el, parse(name), Math.min(1.4, t * .6));
    el._seqT = setTimeout(() => runSeq(el, i + 1), t * 1000);
  }

  function tilt(el) {
    const max = +(el.dataset.tilt || 14);
    const host = el.closest('.ph-stage, .stage, section') || document.body;
    host.addEventListener('pointermove', e => {
      const r = host.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      const b = parse(el.dataset.angle);
      apply(el, [b[0] - y * max, b[1] + x * max * 1.6, b[2], b[3], b[4], b[5]], .5);
    });
    host.addEventListener('pointerleave', () => apply(el, parse(el.dataset.angle), 1));
  }

  const scrollers = [];
  function onScroll() {
    for (const el of scrollers) {
      const [a, b] = el.dataset.scroll.split('>').map(parse);
      const r = el.getBoundingClientRect(), vh = innerHeight;
      const t = Math.max(0, Math.min(1, (vh - r.top) / (vh * .8)));
      apply(el, lerp(a, b, t), .15);
    }
  }
  addEventListener('scroll', onScroll, { passive: true });

  // 지시선: .ph-stage 안의 .ph-note[data-for][data-point]
  function lines(stage) {
    const notes = [...stage.querySelectorAll('.ph-note[data-for]')];
    if (!notes.length) return;
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.classList.add('ph-lines'); stage.appendChild(svg);
    notes.forEach(n => {
      const ph = stage.querySelector(n.dataset.for); if (!ph) return;
      const [x, y] = n.dataset.point.split(/\s+/).map(Number);
      const m = document.createElement('i');
      m.style.cssText = `position:absolute;left:${x * 100}%;top:${y * 100}%;width:1px;height:1px;pointer-events:none`;
      ph.querySelector('.ph-screen').appendChild(m); n._m = m;
      n._p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      n._c = document.createElementNS('http://www.w3.org/2000/svg', 'circle'); n._c.setAttribute('r', 3.5);
      svg.append(n._p, n._c);
    });
    const draw = () => {
      if (stage.isConnected && stage.getBoundingClientRect().bottom > 0) {
        const s = stage.getBoundingClientRect();
        notes.forEach(n => {
          if (!n._m) return;
          const p = n._m.getBoundingClientRect(), b = n.getBoundingClientRect();
          const px = p.left - s.left, py = p.top - s.top;
          const left = b.left + b.width / 2 < p.left;            // 메모가 점의 왼쪽에 있나
          const nx = (left ? b.right + 8 : b.left - 8) - s.left, ny = b.top + Math.min(b.height / 2, 14) - s.top;
          const kx = nx + (px - nx) * .35;
          n._p.setAttribute('d', `M${nx},${ny} H${kx} L${px},${py}`);
          n._c.setAttribute('cx', px); n._c.setAttribute('cy', py);
        });
      }
      requestAnimationFrame(draw);
    };
    requestAnimationFrame(draw);
  }

  // 사진 목업: 네 꼭짓점 → matrix3d (호모그래피)
  const adj = m => [m[4] * m[8] - m[5] * m[7], m[2] * m[7] - m[1] * m[8], m[1] * m[5] - m[2] * m[4], m[5] * m[6] - m[3] * m[8], m[0] * m[8] - m[2] * m[6], m[2] * m[3] - m[0] * m[5], m[3] * m[7] - m[4] * m[6], m[1] * m[6] - m[0] * m[7], m[0] * m[4] - m[1] * m[3]];
  const mm = (a, b) => { const c = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { let s = 0; for (let k = 0; k < 3; k++) s += a[3 * i + k] * b[3 * k + j]; c[3 * i + j] = s; } return c; };
  const mv = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
  const basis = p => { const m = [p[0], p[2], p[4], p[1], p[3], p[5], 1, 1, 1]; const v = mv(adj(m), [p[6], p[7], 1]); return mm(m, [v[0], 0, 0, 0, v[1], 0, 0, 0, v[2]]); };
  function quadMatrix(w, h, q) {
    const t = mm(basis(q), adj(basis([0, 0, w, 0, w, h, 0, h])));
    const n = t.map(v => v / t[8]);
    return `matrix3d(${n[0]},${n[3]},0,${n[6]},${n[1]},${n[4]},0,${n[7]},0,0,1,0,${n[2]},${n[5]},0,${n[8]})`;
  }
  function photo(el) {
    if (el._ph) return; el._ph = true;
    const bg = el.querySelector('img.bg');
    const screens = [...el.children].filter(k => k !== bg && k.matches('img, video, .scr'));
    const W = +(el.dataset.screenW || 390), H = +(el.dataset.screenH || 844);
    const warp = document.createElement('div'); warp.className = 'ph-warp';
    warp.style.width = W + 'px'; warp.style.height = H + 'px';
    warp.style.borderRadius = (el.dataset.radius || 46) + 'px';
    screens.forEach(s => { s.classList.add('scr'); warp.appendChild(s); });
    if (!screens.some(s => s.hasAttribute('data-only'))) screens[0]?.classList.add('on');
    el.appendChild(warp);
    const fit = () => {
      const w = el.clientWidth, h = el.clientHeight; if (!w) return;
      const q = el.dataset.quad.split(/[\s,]+/).map(Number).map((v, i) => v * (i % 2 ? h : w));
      warp.style.transform = quadMatrix(W, H, q);
    };
    (bg.complete ? fit() : bg.addEventListener('load', fit));
    new ResizeObserver(fit).observe(el);
    if (el.dataset.every && screens.length > 1) {
      let i = 0;
      setInterval(() => { screens[i].classList.remove('on'); i = (i + 1) % screens.length; screens[i].classList.add('on'); }, +el.dataset.every);
    }
  }

  function init(root = document) {
    root.querySelectorAll('.ph').forEach(mount);
    root.querySelectorAll('.ph-photo').forEach(photo);
    root.querySelectorAll('.ph-stage').forEach(st => { if (!st._lines) { st._lines = 1; lines(st); } });
    onScroll();
  }
  window.Phone = { init, angle: (el, a, dur) => apply(el, parse(a), dur), PRESETS, quadMatrix };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', () => init()) : init();
})();
