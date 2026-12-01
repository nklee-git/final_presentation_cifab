/* Si:FAB 합본 v2 — 장면 기반 문서/발표 모드 + 장면 연출 */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const body = document.body;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const isPresenter = new URLSearchParams(location.search).has('presenter');
  const all = $$('.scene');
  const deck = all.filter(s => !s.hasAttribute('data-hidden'));
  const status = $('.sr-status');
  const notesPanel = $('.notes-panel');
  const ACTS = window.SIFAB_ACTS || [];
  const GD = window.SiFabDemo;
  const peerOrigin = location.protocol === 'file:' ? '*' : location.origin;
  const isPeerOrigin = e => location.protocol === 'file:' ? e.origin === 'null' : e.origin === location.origin;
  let cur = 0, presenterWin = null, hudTimer = 0, jumpBuf = '', jumpTimer = 0;

  /* =========================================================
     연출 부품
     ========================================================= */

  /* 숫자 카운트업: <span data-count="102" data-prefix="+" data-suffix="%" data-dec="0"> */
  function countUp(el) {
    const to = parseFloat(el.dataset.count), dec = +(el.dataset.dec || 0);
    const pre = el.dataset.prefix || '', suf = el.dataset.suffix || '';
    const fmt = v => pre + v.toLocaleString('ko-KR', { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suf;
    if (reduced) { el.textContent = fmt(to); return; }
    const dur = +(el.dataset.dur || 1600), t0 = performance.now() + +(el.dataset.delay || 0);
    const id = el._cu = (el._cu || 0) + 1;
    const tick = now => {
      if (el._cu !== id) return;
      const k = Math.min(1, Math.max(0, (now - t0) / dur));
      el.textContent = fmt(to * (1 - Math.pow(1 - k, 4)));
      if (k < 1) requestAnimationFrame(tick);
    };
    el.textContent = fmt(0);
    requestAnimationFrame(tick);
  }

  /* 웨이퍼: 다이 격자 + 박막 간섭색 + 반사광 + 결함 스캔 (canvas 2D) */
  function wafer(canvas, opt = {}) {
    const ctx = canvas.getContext('2d');
    const defects = new Set(opt.defects || []);
    let raf = 0, running = false, t0 = performance.now(), size = 0, dpr = 1;
    const resize = () => {
      dpr = Math.min(2, devicePixelRatio || 1);
      size = Math.round(canvas.clientWidth * dpr);
      canvas.width = canvas.height = size;
    };
    const draw = now => {
      const t = (now - t0) / 1000;
      const S = size, c = S / 2, R = S * 0.46;
      ctx.clearRect(0, 0, S, S);
      ctx.save();
      ctx.translate(c, c);
      ctx.rotate(reduced ? 0 : t * (opt.spin ?? 0.06));
      // 본체 + 노치
      ctx.beginPath();
      ctx.arc(0, 0, R, Math.PI / 2 + 0.035, Math.PI / 2 - 0.035 + Math.PI * 2);
      ctx.arc(0, R, R * 0.028, 0, Math.PI, true);
      ctx.closePath();
      const base = ctx.createRadialGradient(-R * .3, -R * .3, R * .1, 0, 0, R);
      base.addColorStop(0, '#2a3b46'); base.addColorStop(1, '#0d1820');
      ctx.fillStyle = base; ctx.fill();
      ctx.save(); ctx.clip();
      // 다이 격자
      const n = opt.dies || 34, d = (2 * R) / n, gap = Math.max(1, d * 0.07);
      const th = reduced ? 0 : t * (opt.spin ?? 0.06), cs = Math.cos(th), sn = Math.sin(th);
      const scanY = ((t * 0.35) % 1.2) * 2 * R - R;
      let k = 0;
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const x = -R + i * d, y = -R + j * d, cx = x + d / 2, cy = y + d / 2;
        const r = Math.hypot(cx, cy) / R;
        if (r > 0.965) continue;
        k++;
        // 금속성 다이: 왼쪽 위 조명 기준 밝기 (회전해도 조명은 고정)
        const wx = (cx * cs - cy * sn) / R, wy = (cx * sn + cy * cs) / R;
        const lit = 0.5 - 0.32 * (wx * 0.6 + wy * 0.8) + 0.04 * Math.sin(i * 12.9898 + j * 78.233);
        const L = 16 + 30 * Math.max(0, Math.min(1, lit));
        ctx.fillStyle = `hsl(198, 22%, ${L}%)`;
        ctx.fillRect(x + gap / 2, y + gap / 2, d - gap, d - gap);
        // 다이 안 회로 패턴 (밝은 띠 하나)
        ctx.fillStyle = `hsla(190, 40%, ${L + 12}%, .5)`;
        ctx.fillRect(x + d * .22, y + d * .22, d * .56, d * .14);
        const ring = opt.pattern === 'ring' && r > 0.78 && ((i * 73 + j * 151) % 9) < 2;
        if (defects.has(k) || ring) {
          if (!opt.scan || reduced || scanY > y) {
            ctx.fillStyle = 'rgba(255,107,94,.95)';
            ctx.shadowColor = 'rgba(255,107,94,.9)'; ctx.shadowBlur = d * .8;
            ctx.fillRect(x + gap / 2, y + gap / 2, d - gap, d - gap);
            ctx.shadowBlur = 0;
          }
        }
      }
      // 박막 간섭(무지개빛)을 은은하게 덧칠
      const ir = ctx.createConicGradient ? ctx.createConicGradient(t * 0.15, 0, 0) : null;
      if (ir) {
        [['#3CDBE9', 0], ['#7B6CF6', .2], ['#E6B85C', .38], ['#2EC4A6', .55], ['#3CDBE9', .72], ['#B06CF6', .86], ['#3CDBE9', 1]]
          .forEach(([c2, o]) => ir.addColorStop(o, c2));
        ctx.globalCompositeOperation = 'soft-light';
        ctx.globalAlpha = .85;
        ctx.fillStyle = ir; ctx.fillRect(-R, -R, 2 * R, 2 * R);
        ctx.globalAlpha = 1;
      }
      // 반사광 띠
      const sweep = ctx.createLinearGradient(-R, -R, R, R);
      const p = reduced ? 0.45 : (Math.sin(t * 0.5) + 1) / 2;
      sweep.addColorStop(Math.max(0, p - 0.18), 'rgba(255,255,255,0)');
      sweep.addColorStop(p, 'rgba(220,245,255,.22)');
      sweep.addColorStop(Math.min(1, p + 0.18), 'rgba(255,255,255,0)');
      ctx.globalCompositeOperation = 'lighter';
      ctx.fillStyle = sweep; ctx.fillRect(-R, -R, 2 * R, 2 * R);
      ctx.globalCompositeOperation = 'source-over';
      // 스캔 라인
      if (opt.scan && !reduced) {
        const sy = scanY;
        const g = ctx.createLinearGradient(0, sy - R * .08, 0, sy);
        g.addColorStop(0, 'rgba(60,219,233,0)'); g.addColorStop(1, 'rgba(60,219,233,.55)');
        ctx.fillStyle = g; ctx.fillRect(-R, sy - R * .08, 2 * R, R * .08);
      }
      ctx.restore();
      // 테두리
      ctx.lineWidth = S * 0.004;
      ctx.strokeStyle = 'rgba(180,230,240,.55)';
      ctx.stroke();
      ctx.restore();
      if (running && !reduced) raf = requestAnimationFrame(draw);
    };
    const start = () => { if (running) return; running = true; resize(); raf = requestAnimationFrame(draw); };
    const stop = () => { running = false; cancelAnimationFrame(raf); };
    addEventListener('resize', () => { if (running) resize(); });
    return { start, stop };
  }

  /* 멈춘 시간 타이머: 3일 2시간에서 계속 늘어남 */
  function stallTimer(el) {
    const base = (3 * 24 + 2) * 3600 + 14 * 60 + 7, t0 = Date.now();
    const p = v => String(v).padStart(2, '0');
    const tick = () => {
      const s = base + Math.floor((Date.now() - t0) / 1000);
      const d = Math.floor(s / 86400), h = Math.floor(s / 3600) % 24, m = Math.floor(s / 60) % 60, x = s % 60;
      el.innerHTML = `${d}d ${p(h)}<span class="colon">:</span>${p(m)}<span class="colon">:</span>${p(x)}`;
    };
    tick(); return setInterval(tick, 1000);
  }

  /* 한국식 큰 수: 3628800 -> "362만 8,800", 2.43e18 -> "243경" */
  function koBig(n) {
    const units = [['경', 1e16], ['조', 1e12], ['억', 1e8], ['만', 1e4]];
    for (let i = 0; i < units.length; i++) {
      const [u, v] = units[i];
      if (n >= v) {
        const head = Math.floor(n / v), rest = n - head * v;
        const next = units[i + 1];
        const tail = next && rest >= next[1] ? ` ${Math.floor(rest / next[1]).toLocaleString('ko-KR')}${next[0]}` : (!next && rest ? ` ${Math.round(rest).toLocaleString('ko-KR')}` : '');
        return head.toLocaleString('ko-KR') + u + tail;
      }
    }
    return Math.round(n).toLocaleString('ko-KR');
  }

  function initExplode(root) {
    const r = $('input', root), out = $('.readout b', root), row = $('.lotrow', root), lbl = $('.lots', root);
    const fact = n => { let f = 1; for (let i = 2; i <= n; i++) f *= i; return f; };
    const upd = () => {
      const n = +r.value;
      r.style.setProperty('--fill', ((n - r.min) / (r.max - r.min) * 100) + '%');
      out.textContent = koBig(fact(n));
      lbl.textContent = n;
      row.innerHTML = Array.from({ length: n }, (_, i) => `<i style="animation-delay:${i * 20}ms">${i + 1}</i>`).join('');
      r.setAttribute('aria-valuetext', `lot ${n}개, 순서의 경우의 수 ${koBig(fact(n))} 가지`);
    };
    r.addEventListener('input', upd); upd();
  }

  /* 가동률 곡선: 장면에 들어오면 가동률이 50%→92%로 올라가며 곡선이 그려지고, 이후엔 직접 조작 */
  function initKingman(root) {
    const r = $('input', root), svg = $('svg', root), out = $('.readout b', root), uOut = $('.u', root);
    const W = 800, H = 340, U0 = 50, U1 = 95, YMAX = 20;
    const X = u => (u - U0) / (U1 - U0) * W, Y = m => H - Math.min(m, YMAX) / YMAX * H;
    const M = u => u / (100 - u);
    const NS = 'http://www.w3.org/2000/svg';
    const mk = (tag, at, txt) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt) e.textContent = txt; return e; };
    [5, 10, 15, 20].forEach(v => { $('.grid', svg).append(mk('line', { x1: 0, x2: W, y1: Y(v), y2: Y(v) })); $('.yt', svg).append(mk('text', { x: -12, y: Y(v) + 5, 'text-anchor': 'end' }, '×' + v)); });
    [50, 60, 70, 80, 90, 95].forEach(v => $('.xt', svg).append(mk('text', { x: X(v), y: H + 28, 'text-anchor': 'middle' }, v + '%')));
    const dz = $('.danger-zone', svg); dz.setAttribute('x', X(85)); dz.setAttribute('width', W - X(85));
    const path = upto => {
      const pts = [];
      for (let u = U0; u <= upto + 1e-6; u += 0.25) pts.push([X(u), Y(M(u))]);
      const d = 'M' + pts.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join(' L');
      $('.lineq', svg).setAttribute('d', d);
      $('.area', svg).setAttribute('d', d + ` L${pts.at(-1)[0].toFixed(1)} ${H} L0 ${H} Z`);
    };
    let reach = U0, anim = 0;
    const set = (u, user) => {
      const m = M(u);
      reach = Math.max(reach, u);
      path(user ? U1 : reach);
      r.value = Math.round(u);
      r.style.setProperty('--fill', ((u - U0) / (U1 - U0) * 100) + '%');
      const cx = X(u), cy = Y(m);
      $('.dot', svg).setAttribute('cx', cx); $('.dot', svg).setAttribute('cy', cy);
      $('.guide', svg).setAttribute('x1', cx); $('.guide', svg).setAttribute('x2', cx); $('.guide', svg).setAttribute('y1', cy);
      const tip = $('.tip', svg); tip.setAttribute('transform', `translate(${cx} ${cy})`);
      const label = '×' + (m < 10 ? m.toFixed(1) : Math.round(m));
      $('text', tip).textContent = label;
      out.textContent = m < 10 ? m.toFixed(1) : Math.round(m);
      uOut.textContent = Math.round(u);
      root.classList.toggle('hot', u >= 85);
      r.setAttribute('aria-valuetext', `가동률 ${Math.round(u)}%, 대기 시간은 처리 시간의 ${m.toFixed(1)}배`);
    };
    const play = () => {
      cancelAnimationFrame(anim); reach = U0;
      if (reduced) { set(90, true); return; }
      const t0 = performance.now() + 700, dur = 3200;
      const step = now => {
        const k = Math.min(1, Math.max(0, (now - t0) / dur));
        const e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;   // 천천히 → 빠르게 → 천천히
        set(U0 + (92 - U0) * e, false);
        if (k < 1) anim = requestAnimationFrame(step); else path(U1);
      };
      anim = requestAnimationFrame(step);
    };
    r.addEventListener('input', () => { cancelAnimationFrame(anim); set(+r.value, true); });
    set(U0, false);
    root._play = play;
  }

  /* 28 결과: 웨이퍼 평균 판매가 슬라이더 → 추가 출하 1,550장의 금액 환산 */
  function initWaferValue(root) {
    const r = $('.wv-range', root), WAFERS = 62 * 25, KRW = 1350, YEAR = 365 / 33;
    const out = k => $(`[data-wv="${k}"]`, root);
    const nodes = $$('[data-wv-p]', root);
    const usd = v => '$' + Math.round(v).toLocaleString('en-US');
    const eok = won => { const e = won / 1e8; return e >= 10000 ? '₩' + (e / 10000).toFixed(2) + '조' : '₩' + Math.round(e).toLocaleString('ko-KR') + '억'; };
    let anim = 0;
    const set = v => {
      const lo = +r.min, hi = +r.max;
      r.value = v; r.style.setProperty('--fill', ((v - lo) / (hi - lo) * 100) + '%');
      const won = WAFERS * v * KRW;
      out('usd').textContent = usd(v); out('usd2').textContent = usd(v);
      out('krw').textContent = eok(won); out('year').textContent = eok(won * YEAR);
      let near = null, d = Infinity;
      nodes.forEach(b => { const x = Math.abs(+b.dataset.wvP - v); if (x < d) { d = x; near = b; } });
      nodes.forEach(b => b.setAttribute('aria-pressed', b === near && d <= 1000));
      out('node').textContent = d <= 1000 ? near.firstChild.textContent + '급' : '직접 입력';
      r.setAttribute('aria-valuetext', `웨이퍼 장당 ${usd(v)}, 33일 추가 매출 ${eok(won)}, 연 환산 ${eok(won * YEAR)}`);
    };
    const go = (to, dur = 900) => {
      cancelAnimationFrame(anim);
      const from = +r.value, t0 = performance.now();
      if (reduced) { set(to); return; }
      const step = now => {
        const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        set(Math.round((from + (to - from) * e) / 100) * 100);
        if (k < 1) anim = requestAnimationFrame(step); else set(to);
      };
      anim = requestAnimationFrame(step);
    };
    r.addEventListener('input', () => { cancelAnimationFrame(anim); set(+r.value); });
    nodes.forEach(b => b.addEventListener('click', () => go(+b.dataset.wvP, 700)));
    set(+r.value);
    root._wvPlay = () => { set(+r.min); go(18500, 1600); };
  }

  /* 단계(step) 장면: 발표 중 →키로 장면 안의 단계를 하나씩 진행 */
  function setStep(s, k) {
    const max = +s.dataset.steps;
    k = Math.max(0, Math.min(max, k));
    s._step = k; s.dataset.curstep = k;
    // 레이아웃 계산이 끼어들기 전에 지연 클래스를 먼저 정해 둔다(전환 지연이 .on 보다 먼저 반영돼야 함)
    $$('[data-zslow]', s).forEach(el => el.classList.toggle('zslow', el.dataset.zslow.split(',').filter(Boolean).map(Number).includes(k)));
    $$('[data-step]', s).forEach(el => el.classList.toggle('on', k >= +el.dataset.step));
    $$('[data-only]', s).forEach(el => {
      const was = el.classList.contains('on'), on = el.dataset.only.split(',').map(Number).includes(k);
      el.classList.toggle('on', on);
      if (on && !was) $$('[data-count]', el).forEach(countUp);
    });
    $$('[data-goto]', s).forEach(el => el.setAttribute('aria-pressed', +el.dataset.goto === k));
    const arch = $('.arch-window', s);
    if (arch) focusArchitecture(arch, k);
    $$('[data-zoom]', s).forEach(z => zoomTo(z, k));
    $$('canvas[data-synth]', s).forEach(cv => drawSynth(cv, k));
    $$('[data-wvcalc]', s).forEach(w => { if (!w._wvPlay) initWaferValue(w); if (k === 1 && s._wvAt !== 1) w._wvPlay(); });
    s._wvAt = k;
    if (!isPresenter && body.classList.contains('present') && deck[cur] === s) sendPresenter();
    return k;
  }

  const archLabels = ['', '운영 데이터 처리', '웹 대시보드 · 원인 분석', '유니티 반송 시각화',
    '머신러닝 결과 저장', '장애관리 앱', 'A/B 보고서 배포'];

  function focusArchitecture(frame, step) {
    const board = $('.arch', frame);
    const targets = $$(`[data-arch-focus~="${step}"]`, board);
    board.classList.toggle('is-focused', targets.length > 0);
    $$('.in-focus', board).forEach(n => n.classList.remove('in-focus'));
    $('.arch-caption', frame.closest('.scene')).textContent = archLabels[step];
    if (!targets.length) { board.style.transform = ''; return; }

    let left = Infinity, top = Infinity, right = 0, bottom = 0;
    for (const el of targets) {
      el.classList.add('in-focus');
      el.closest('.box').classList.add('in-focus');
      let x = 0, y = 0;
      for (let n = el; n && n !== board; n = n.offsetParent) {
        x += n.offsetLeft;
        y += n.offsetTop;
      }
      left = Math.min(left, x); top = Math.min(top, y);
      right = Math.max(right, x + el.offsetWidth); bottom = Math.max(bottom, y + el.offsetHeight);
    }
    $$(`[data-arch-wire="${step}"]`, board).forEach(n => n.classList.add('in-focus'));
    const w = frame.clientWidth, h = frame.clientHeight;
    if (!w || !h) return;
    const scale = Math.min(2.25, .96 * w / (right - left), .92 * h / (bottom - top));
    // Relative translations also scale with the slide in notes and presenter views.
    const x = 50 - 50 * (left + right) * scale / w;
    const y = 50 - 50 * (top + bottom) * scale / h;
    board.style.transform = `translate(${x}%, ${y}%) scale(${scale})`;
  }

  /* 전체 화면 캡처를 단계마다 중요한 부분으로 확대 (data-f{단계}="x y w h", 이미지 대비 비율) */
  function zoomTo(z, k) {
    const cw = z.clientWidth, ch = z.clientHeight;
    if (!cw || !ch) return;
    $$('.zshot', z).forEach(shot => {
      const iw = +shot.dataset.w, ih = +shot.dataset.h, inner = $('.zin', shot);
      const f = (shot.dataset['f' + k] || shot.dataset.f || '0 0 1 1').split(/\s+/).map(Number);
      const [fx, fy, fw, fh] = f;
      const fit = Math.min(cw / iw, ch / ih);
      // 보여줄 영역은 제목 아래~화면 아래 사이(안전 영역)에 꽉 차게 맞춘다
      const u = cw / 1600, sceneEl = z.closest('.scene'), head = $('.zhead', sceneEl);
      let top = ch * 0.2;
      if (head) {
        const hideAt = head.dataset.only;   // 제목이 data-only 단계에서만 보이면, 그 밖의 단계는 화면을 위까지 넓게 쓴다
        if (hideAt && !hideAt.split(',').map(Number).includes(k)) top = 36 * u;
        else { const hb = head.getBoundingClientRect(), zb = z.getBoundingClientRect(); top = Math.max(0, hb.bottom - zb.top) + 14 * u; }
      }
      const left = cw * 0.04, right = cw * 0.96, bottom = ch - 18 * u;
      const sw = right - left, sh = Math.max(bottom - top, ch * 0.4);
      const hs = shot.dataset['h' + k], hb = hs ? hs.split(/\s+/).map(Number) : null;
      // 영역(+강조 박스)을 안전 영역 가운데에 놓는 변환을 계산
      const place = (fx, fy, fw, fh, hb) => {
        // 보여줄 영역이 화면 가로를 꽉 채우도록 확대한다(좌우에 캡처 여백이 남지 않게)
        let sc = sw / (fw * iw);
        sc = Math.max(fit * 0.5, Math.min(sc, fit * 5));
        const W = iw * sc, H = ih * sc;
        // 가로: 영역 중심을 화면 중앙에, 이미지 가장자리 밖(어두운 여백)은 보이지 않게 고정
        const cxo = shot.dataset['c' + k];   // 강조 박스가 길 때 가로 중심을 따로 지정(data-c{단계}=0~1)
        const cxf = (hb && cxo) ? +cxo : hb ? hb[0] + hb[2] / 2 : fx + fw / 2;
        let tx = cw / 2 - cxf * W;
        tx = W >= cw ? Math.min(0, Math.max(cw - W, tx)) : (cw - W) / 2;
        // 세로: 영역이 안전 영역에 들어가면 영역 중심, 넘치면 강조 박스(없으면 영역) 중심을 안전 영역 중앙에
        const cyv = (hb ? hb[1] + hb[3] / 2 : fy + fh / 2) * H;
        let ty = top + sh / 2 - cyv;
        const ya = shot.dataset['ya' + k];   // 이미지의 세로 위치(0~1)를 안전 영역 맨 위에 맞춤(큰 박스가 제목 밑에 가려지지 않게)
        if (ya) ty = top + 10 * u - (+ya) * H;
        if (H >= ch) ty = Math.min(ty, top - 0, ch * 0.3);
        if (H >= ch) ty = Math.max(ch - H, ty);
        return { tx, ty, sc, W, H };
      };
      const { tx, ty, sc, W, H } = place(fx, fy, fw, fh, hb);
      // 제목 뒤로 화면이 비쳐 보이지 않게 위쪽을 부드럽게 지운다(선으로 끊기지 않도록 그라데이션 마스크)
      const mk = `linear-gradient(180deg, transparent ${Math.max(0, top - 30 * u)}px, #000 ${top + 56 * u}px)`;
      shot.style.webkitMaskImage = mk; shot.style.maskImage = mk;
      sceneEl.style.setProperty('--ztop', top + 'px');
      const zo = (shot.dataset.zout || '').split(',').filter(Boolean).map(Number);
      shot.classList.toggle('zout', zo.includes(k));
      shot.classList.toggle('zslow', (shot.dataset.zslow || '').split(',').filter(Boolean).map(Number).includes(k));
      inner.style.width = iw + 'px'; inner.style.height = ih + 'px';
      const finalT = `translate(${tx}px, ${ty}px) scale(${sc})`;
      clearTimeout(shot._zt);
      const pre = shot.dataset['pre' + k];
      if (pre) {
        // 두 단계 이동: 먼저 pre 영역(예: 아래로 스크롤해 표를 보여줌)을 보여 준 뒤, 잠시 후 최종 영역으로 옆 이동
        const [px, py, pw, ph] = pre.split(/\s+/).map(Number), p = place(px, py, pw, ph, null);
        inner.style.transform = `translate(${p.tx}px, ${p.ty}px) scale(${p.sc})`;
        inner.style.transitionDuration = '';
        shot._zt = setTimeout(() => { if (shot.dataset['zt' + k]) inner.style.transitionDuration = shot.dataset['zt' + k] + 's'; inner.style.transform = finalT; }, +(shot.dataset['predelay' + k] || 1500));
      } else { inner.style.transitionDuration = shot.dataset['zt' + k] ? shot.dataset['zt' + k] + 's' : ''; inner.style.transform = finalT; }
      const hl = $('.zhl', shot), h = shot.dataset['h' + k];
      if (hl) {
        clearTimeout(shot._zh);
        const setBox = () => { const [x, y, w, hh] = h.split(/\s+/).map(Number); Object.assign(hl.style, { left: x * 100 + '%', top: y * 100 + '%', width: w * 100 + '%', height: hh * 100 + '%' }); };
        if (h && pre && shot.dataset['hlate' + k]) {
          // 두 단계 이동이면: 기존 포커스를 먼저 풀고, 이동이 끝난 뒤 새 위치에 포커스
          hl.classList.remove('on');
          shot._zh = setTimeout(() => {
            hl.style.transition = 'opacity .4s'; setBox(); void hl.offsetWidth; hl.style.transition = '';
            hl.classList.add('on');
          }, +(shot.dataset['predelay' + k] || 1500) + 600);
        } else if (h) { setBox(); hl.classList.add('on'); }
        else hl.classList.remove('on');
      }
      // 이 단계에 보이는 화면이면, 강조 박스의 화면 위치를 기억
      const only = shot.dataset.only;
      if (h && (!only || only.split(',').map(Number).includes(k))) {
        const [x, y, w, hh] = h.split(/\s+/).map(Number);
        z._hl = { l: tx + x * W, t: ty + y * H, r: tx + (x + w) * W, b: ty + (y + hh) * H };
      }
    });
    placeCaption(z, k);
  }

  /* 설명 상자를 강조 박스와 가장 덜 겹치는 자리로 옮김 */
  function placeCaption(z, k) {
    const s = z.closest('.scene'), cw = z.clientWidth, ch = z.clientHeight, u = cw / 1600;
    const cap = $$('.zcap', s).find(c => c.dataset.only.split(',').map(Number).includes(k));
    const hl = z._hl; z._hl = null;
    if (!cap) return;
    const w = cap.offsetWidth, h = cap.offsetHeight, m = 80 * u;
    const spots = [
      [m, ch - h - 60 * u], [cw - w - m, ch - h - 140 * u], [m, ch * .4], [cw - w - m, ch * .4],
      [cw - w - m, ch * .3], [m, ch * .3], [(cw - w) / 2, ch - h - 60 * u],
    ];
    let best = spots[0], bestO = Infinity;
    for (const [l, t] of spots) {
      const o = !hl ? 0 : Math.max(0, Math.min(l + w, hl.r + 20) - Math.max(l, hl.l - 20)) * Math.max(0, Math.min(t + h, hl.b + 20) - Math.max(t, hl.t - 20));
      if (o < bestO - 1) { bestO = o; best = [l, t]; }
    }
    Object.assign(cap.style, { left: best[0] + 'px', top: best[1] + 'px', right: 'auto', bottom: 'auto' });
  }
  addEventListener('resize', () => $$('.scene.in [data-zoom]').forEach(z => zoomTo(z, z.closest('.scene')._step || 0)));
  const autoSteps = new Map();
  function autoplaySteps(s) {
    if ($('.arch-window', s)) { setStep(s, 0); return; }
    if (autoSteps.has(s)) return;
    if (reduced) { setStep(s, +s.dataset.steps); return; }
    setStep(s, 0);
    autoSteps.set(s, setInterval(() => {
      const k = (s._step || 0) + 1;
      if (k > +s.dataset.steps) { clearInterval(autoSteps.get(s)); return; }
      setStep(s, k);
    }, +(s.dataset.every || 3200)));
  }
  function stopSteps(s) { clearInterval(autoSteps.get(s)); autoSteps.delete(s); }
  document.addEventListener('click', e => {
    const g = e.target.closest('[data-goto]');
    if (!g) return;
    const s = g.closest('.scene'); stopSteps(s); setStep(s, +g.dataset.goto);
  });

  /* 글자 한 자씩 타이핑 */
  function typeText(el) {
    const txt = el.dataset.type, delay = +(el.dataset.delay || 0);
    clearTimeout(el._t);
    if (reduced) { el.textContent = txt; return; }
    el.textContent = ''; let i = 0;
    const tick = () => { el.textContent = txt.slice(0, ++i); if (i < txt.length) el._t = setTimeout(tick, 38); };
    el._t = setTimeout(tick, delay);
  }

  /* 위에서 내려다본 FAB: 장비 베이 + 레일 위를 도는 OHT */
  function fabFloor(canvas) {
    const ctx = canvas.getContext('2d');
    let raf = 0, run = false, W = 0, H = 0;
    const t0 = performance.now();
    const bays = 8, toolsPerSide = 9;
    const rnd = i => { const x = Math.sin(i * 91.7) * 43758.5; return x - Math.floor(x); };
    const size = () => { const d = Math.min(2, devicePixelRatio || 1); W = canvas.width = canvas.clientWidth * d; H = canvas.height = canvas.clientHeight * d; };
    const draw = now => {
      const t = (now - t0) / 1000;
      ctx.clearRect(0, 0, W, H);
      const padX = W * .04, padY = H * .08, bw = (W - padX * 2) / bays, spine = H * .5;
      ctx.lineWidth = Math.max(1, W * .0015);
      ctx.strokeStyle = 'rgba(60,219,233,.4)';
      ctx.beginPath(); ctx.moveTo(padX, spine); ctx.lineTo(W - padX, spine); ctx.stroke();
      for (let b = 0; b < bays; b++) {
        const x0 = padX + b * bw + bw * .2, x1 = x0 + bw * .6;
        for (const dir of [-1, 1]) {
          const yEnd = spine + dir * (H * .5 - padY);
          ctx.strokeStyle = 'rgba(60,219,233,.22)';
          ctx.beginPath(); ctx.moveTo(x0, spine); ctx.lineTo(x0, yEnd); ctx.lineTo(x1, yEnd); ctx.lineTo(x1, spine); ctx.stroke();
          for (let k = 0; k < toolsPerSide; k++) {
            const y = spine + dir * (H * .06 + k * (H * .5 - padY - H * .06) / toolsPerSide);
            for (const xx of [x0 - bw * .14, x1 + bw * .04]) {
              const id = b * 100 + k * 3 + (dir > 0 ? 50 : 0) + (xx > x0 ? 1 : 0);
              const r = rnd(id);
              let c = 'rgba(169,190,198,.35)';
              if (r > .975) c = `rgba(255,107,94,${.55 + .45 * Math.sin(t * 4 + id)})`;
              else if (r > .94) c = 'rgba(245,184,65,.85)';
              ctx.fillStyle = c; ctx.fillRect(xx, y - H * .013, bw * .1, H * .026);
            }
          }
          const seg = Math.abs(yEnd - spine), L = 2 * seg + (x1 - x0);
          for (let v = 0; v < 2; v++) {
            const d = (t * W * .05 + v * L / 2 + b * 37 + (dir > 0 ? 80 : 0)) % L;
            let px, py;
            if (d < seg) { px = x0; py = spine + dir * d; }
            else if (d < seg + (x1 - x0)) { px = x0 + (d - seg); py = yEnd; }
            else { px = x1; py = yEnd - dir * (d - seg - (x1 - x0)); }
            ctx.fillStyle = '#3CDBE9'; ctx.shadowColor = '#3CDBE9'; ctx.shadowBlur = W * .006;
            ctx.fillRect(px - W * .003, py - W * .003, W * .006, W * .006); ctx.shadowBlur = 0;
          }
        }
      }
      if (run && !reduced) raf = requestAnimationFrame(draw);
    };
    addEventListener('resize', () => run && size());
    return { start() { if (run) return; run = true; size(); raf = requestAnimationFrame(draw); }, stop() { run = false; cancelAnimationFrame(raf); } };
  }
  const floors = new Map();

  /* 장비군 공유: 제품 A·B가 서로 다른 경로로 같은 장비군을 함께 쓰는 예시
     작은 대기열 시뮬레이션(먼저 온 순서, 고정 경로, 고정 처리 시간). 단계 1 = 식각 장비 1대 고장.
     시간 단위: 화면 1초 = 공장 1시간(설명용) */
  function shareFlow(canvas, root) {
    const ctx = canvas.getContext('2d');
    const G = ['노광', '식각', '증착', '이온주입', 'CMP', '세정'];
    const CAP = [2, 2, 2, 1, 1, 2];                  // 장비군별 장비 수
    const PT = [1.3, 1.2, 1.3, 1.0, 1.0, 0.8];        // 처리 시간(고장 전 식각 앞 대기 평균 약 0.7 LOT, 고장 후 약 5 LOT)
    const BG = 1;                                    // 고장 나는 장비군
    const AMB = '#F5B841', RED = '#FF6B5E';
    const LOTS = [
      { name: 'A', col: '#3CDBE9', side: 1, route: [0, 1, 2, 5, 4, 1, 3, 5] },
      { name: 'B', col: '#B58CFF', side: -1, route: [3, 1, 5, 0, 2, 1, 4] },
      { side: 1, route: [2, 1, 5] }, { side: -1, route: [0, 1, 4] }, { side: 1, route: [5, 1, 3] },
      { side: -1, route: [4, 1, 2, 0] }, { side: 1, route: [1, 0, 5] }, { side: -1, route: [2, 5, 1] }, { side: 1, route: [3, 1, 0] },
      { side: -1, route: [4, 1, 5] }, { side: 1, route: [0, 2, 1] },
    ];
    const el = k => $('.sf-' + k, root);
    const UI = ['a', 'b'].map(k => ({ step: el(k + '-step'), hr: el(k + '-hr'), wait: el(k + '-wait'), bar: el(k + '-bar'), st: el(k + '-st') }));
    let W = 0, H = 0, d = 1, raf = 0, run = false, t0 = 0, T = 0, lots, tools, queue;
    const size = () => { d = Math.min(2, devicePixelRatio || 1); W = canvas.width = canvas.clientWidth * d; H = canvas.height = canvas.clientHeight * d; };
    const sx = i => W * (.12 + i * .16), sy = () => H * .55, bw = () => W * .1, bh = () => H * .2;
    const travel = (a, b) => .5 + .12 * Math.abs(a - b);
    const reset = () => {
      T = 0;
      tools = CAP.map(n => Array.from({ length: n }, () => ({ lot: null, down: false })));
      queue = G.map(() => []);
      lots = LOTS.map((L, i) => ({ ...L, k: 0, st: 'new', start: i * .6, a: 0, b: 0, t: 0, dur: 0, trail: [], slot: -1, steps: 0, proc: 0, move: 0, wait: 0, qt: 0 }));
    };
    const free = g => tools[g].findIndex(x => !x.lot && !x.down);
    const begin = (l, g, s) => { tools[g][s].lot = l; l.st = 'proc'; l.slot = s; l.t = 0; l.dur = PT[g]; l.a = g; };
    const arrive = (l, g) => { const s = free(g); l.a = g; if (s >= 0) begin(l, g, s); else { l.st = 'queue'; l.qt = 0; queue[g].push(l); } };
    const pull = g => { let s; while (queue[g].length && (s = free(g)) >= 0) begin(queue[g].shift(), g, s); };
    const step = (dt, down) => {
      T += dt;
      const bd = tools[BG][1];
      if (bd.down !== down) { bd.down = down; if (!down) pull(BG); }
      for (const l of lots) {
        if (l.st === 'new') { if (T >= l.start) arrive(l, l.route[0]); continue; }
        if (l.st === 'queue') { l.wait += dt; l.qt += dt; continue; }
        l.t += dt; l[l.st] += dt;
        if (l.t < l.dur) continue;
        if (l.st === 'proc') {
          const g = l.a; tools[g][l.slot].lot = null; l.slot = -1; l.steps++;
          l.k = (l.k + 1) % l.route.length;
          l.st = 'move'; l.b = l.route[l.k]; l.t = 0; l.dur = travel(g, l.b);
          pull(g);
        } else {
          if (l.name) { l.trail.push([l.a, l.b]); if (l.trail.length > 5) l.trail.shift(); }
          arrive(l, l.b);
        }
      }
    };
    // 호: A(와 회색 일부)는 장비 줄 아래로, B(와 회색 일부)는 위로 → 두 경로는 장비 상자 안에서만 만남
    const pt = (a, b, side, u) => {
      const ax = sx(a), bx = sx(b), y = sy() + side * bh() / 2, dep = H * (.06 + .03 * Math.abs(a - b)), cy = y + side * dep * 2, cx = (ax + bx) / 2, m = 1 - u;
      return [m * m * ax + 2 * m * u * cx + u * u * bx, m * m * y + 2 * m * u * cy + u * u * y];
    };
    const arc = (a, b, side, upto = 1) => { ctx.beginPath(); for (let k = 0; k <= 24; k++) { const [x, y] = pt(a, b, side, upto * k / 24); k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); };
    const rgba = (hex, a) => `rgba(${parseInt(hex.slice(1, 3), 16)},${parseInt(hex.slice(3, 5), 16)},${parseInt(hex.slice(5, 7), 16)},${a})`;
    const font = (w, px) => `${w} ${px}px Pretendard Variable, Pretendard, sans-serif`;
    const R = () => 9 * d, GAP = () => 24 * d;
    const dot = (l, x, y) => {
      const r = l.name ? R() : R() * .75;
      ctx.fillStyle = l.name ? l.col : 'rgba(169,190,198,.5)';
      if (l.name) { ctx.shadowColor = l.col; ctx.shadowBlur = 14 * d; }
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      if (l.st === 'queue') {                         // 기다린 시간만큼 주황 테두리가 시계처럼 차오름(1바퀴 = 3시간)
        ctx.strokeStyle = rgba(AMB, .25); ctx.lineWidth = 3 * d; ctx.beginPath(); ctx.arc(x, y, r + 4 * d, 0, Math.PI * 2); ctx.stroke();
        ctx.strokeStyle = AMB; ctx.beginPath(); ctx.arc(x, y, r + 4 * d, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * Math.min(1, l.qt / 3)); ctx.stroke();
      }
      if (l.name) { ctx.fillStyle = '#06131A'; ctx.font = font(800, 11 * d); ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(l.name, x, y + .5 * d); }
    };
    const draw = () => {
      ctx.clearRect(0, 0, W, H);
      lots.filter(l => l.name).forEach(l => l.trail.forEach(([a, b], i) => { ctx.strokeStyle = rgba(l.col, .07 + .05 * i); ctx.lineWidth = 1.4 * d; arc(a, b, l.side); }));
      G.forEach((name, g) => {
        const x = sx(g), y = sy(), w = bw(), h = bh(), q = queue[g], broken = tools[g].some(s => s.down);
        const busy = tools[g].some(s => s.lot) || q.length;
        ctx.fillStyle = broken ? rgba(RED, .08) : 'rgba(14,38,51,.95)';
        ctx.strokeStyle = broken ? rgba(RED, .7) : busy ? 'rgba(60,219,233,.45)' : 'rgba(60,219,233,.15)';
        ctx.lineWidth = 1.4 * d;
        ctx.beginPath(); ctx.roundRect(x - w / 2, y - h / 2, w, h, 10 * d); ctx.fill(); ctx.stroke();
        ctx.fillStyle = busy ? '#EAF4F6' : 'rgba(169,190,198,.45)';
        ctx.font = font(700, H * .04); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(name, x, y - h * .22);
        const n = tools[g].length, sw = w * .34, gap = w * .06, x0 = x - (n * sw + (n - 1) * gap) / 2;
        tools[g].forEach((s, i) => {
          const cx = x0 + i * (sw + gap), cy = y + h * .05, sh = h * .34;
          ctx.fillStyle = s.down ? rgba(RED, .35) : 'rgba(60,219,233,.06)';
          ctx.strokeStyle = s.down ? RED : 'rgba(60,219,233,.3)'; ctx.lineWidth = 1.2 * d;
          ctx.beginPath(); ctx.roundRect(cx, cy, sw, sh, 5 * d); ctx.fill(); ctx.stroke();
          if (s.down) { ctx.strokeStyle = RED; ctx.lineWidth = 2 * d; ctx.beginPath(); ctx.moveTo(cx + sw * .25, cy + sh * .25); ctx.lineTo(cx + sw * .75, cy + sh * .75); ctx.moveTo(cx + sw * .75, cy + sh * .25); ctx.lineTo(cx + sw * .25, cy + sh * .75); ctx.stroke(); }
          if (s.lot) dot(s.lot, cx + sw / 2, cy + sh / 2);
        });
        // 대기열: 상자 왼쪽에 줄을 서서 아래에서 위로 쌓임. 줄 테두리와 "대기 n" 표시
        const qx = x - w / 2 - 17 * d, base = y + h / 2 - 12 * d;
        if (q.length) {
          const top = base - (q.length - 1) * GAP();
          ctx.strokeStyle = rgba(AMB, .55); ctx.lineWidth = 1.2 * d; ctx.setLineDash([4 * d, 4 * d]);
          ctx.beginPath(); ctx.roundRect(qx - 15 * d, top - 15 * d, 30 * d, base - top + 30 * d, 15 * d); ctx.stroke(); ctx.setLineDash([]);
          ctx.fillStyle = AMB; ctx.font = font(700, H * .032); ctx.textAlign = 'center'; ctx.textBaseline = 'bottom';
          ctx.fillText(`대기 ${q.length}`, qx, Math.min(top - 20 * d, y - h / 2 - 8 * d));
        }
        q.forEach((l, i) => dot(l, qx, base - i * GAP()));
        if (broken) {
          ctx.fillStyle = RED; ctx.font = font(700, H * .036); ctx.textAlign = 'center'; ctx.textBaseline = 'top';
          ctx.fillText(`${name} 장비 1대 고장`, x, y + h / 2 + 10 * d);
        }
      });
      lots.filter(l => l.st === 'move').forEach(l => {
        const u = Math.min(1, l.t / l.dur);
        if (l.name) { ctx.strokeStyle = rgba(l.col, .85); ctx.lineWidth = 2.2 * d; arc(l.a, l.b, l.side, u); }
        const [x, y] = pt(l.a, l.b, l.side, u); dot(l, x, y);
      });
      // 오른쪽 카드: 공정 단계, 경과 시간, 처리·이동·대기 비율 막대
      lots.slice(0, 2).forEach((l, i) => {
        const u = UI[i], tot = l.proc + l.move + l.wait;
        if (u.step) u.step.textContent = l.steps;
        if (u.hr) u.hr.textContent = Math.floor(tot);
        if (u.wait) u.wait.textContent = Math.floor(l.wait);
        if (u.st) { u.st.textContent = l.st === 'queue' ? `${G[l.a]} 대기 중` : l.st === 'proc' ? `${G[l.a]} 처리 중` : l.st === 'move' ? `이동 중 → ${G[l.b]}` : '투입 전'; u.st.classList.toggle('is-wait', l.st === 'queue'); }
        if (u.bar && tot) { const [p, m, w] = u.bar.children; p.style.width = 100 * l.proc / tot + '%'; m.style.width = 100 * l.move / tot + '%'; w.style.width = 100 * l.wait / tot + '%'; }
      });
    };
    const frame = now => {
      if (!t0) t0 = now;
      const dt = Math.min(.05, (now - t0) / 1000); t0 = now;
      step(dt, (root._step || 0) >= 1); draw();
      if (run) raf = requestAnimationFrame(frame);
    };
    addEventListener('resize', () => { if (run) { size(); draw(); } });
    return {
      start() {
        if (run) return; run = true; size(); reset(); t0 = 0;
        if (reduced) { for (let i = 0; i < 900; i++) step(.05, i >= 240); draw(); run = false; return; }
        raf = requestAnimationFrame(frame);
      },
      stop() { run = false; cancelAnimationFrame(raf); }
    };
  }
  const shares = new Map();

  /* 웨이퍼맵 불량 패턴 8종 (WM-811K 분류 설명용 합성 그림) */
  const WM = {
    'Center': ['중앙에 집중', (x, y, r, a, h) => r < .32 && h < .8],
    'Donut': ['안쪽 고리 형태', (x, y, r, a, h) => r > .34 && r < .58 && h < .75],
    'Edge-Loc': ['가장자리 한쪽', (x, y, r, a, h) => r > .72 && a > 2.2 && a < 3.4 && h < .8],
    'Edge-Ring': ['가장자리 고리', (x, y, r, a, h) => r > .84 && h < .8],
    'Loc': ['특정 영역에 국소', (x, y, r, a, h) => Math.hypot(x - .28, y + .22) < .2 && h < .85],
    'Near-full': ['거의 전부 불량', (x, y, r, a, h) => h < .86],
    'Random': ['불규칙하게 흩어짐', (x, y, r, a, h) => h < .1],
    'Scratch': ['선·긁힌 자국', (x, y, r, a, h) => Math.abs(y - (x * .9 - .05)) < .045 && x > -.6 && x < .55 && h < .9],
  };
  function drawWafer(cv, type) {
    const d = Math.min(2, devicePixelRatio || 1), S = cv.clientWidth * d; cv.width = cv.height = S;
    const ctx = cv.getContext('2d'), n = 26, c = S / 2, R = S * .47, g = (2 * R) / n;
    ctx.clearRect(0, 0, S, S);
    ctx.beginPath(); ctx.arc(c, c, R, 0, Math.PI * 2); ctx.fillStyle = '#0B2533'; ctx.fill();
    ctx.strokeStyle = 'rgba(60,219,233,.4)'; ctx.lineWidth = d; ctx.stroke();
    const test = WM[type][1];
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const x = (i + .5) / n * 2 - 1, y = (j + .5) / n * 2 - 1, r = Math.hypot(x, y);
      if (r > .94) continue;
      const a = Math.atan2(y, x) + Math.PI, h = (Math.sin(i * 12.9898 + j * 78.233 + type.length) * 43758.5453) % 1;
      ctx.fillStyle = test(x, y, r, a, Math.abs(h)) ? '#FF6B5E' : 'rgba(60,219,233,.28)';
      ctx.fillRect(c - R + i * g + g * .1, c - R + j * g + g * .1, g * .8, g * .8);
    }
  }
  /* 부록 · 604건 점 그림 */
  function initDots(el) {
    if (el.dataset.ready) return; el.dataset.ready = 1;
    const [tp, fn, fp, tn] = el.dataset.dots.split(',').map(Number);
    const cls = [...Array(tp).fill('tp'), ...Array(fn).fill('fn'), ...Array(fp).fill('fp'), ...Array(tn).fill('tn')];
    el.innerHTML = cls.map((c, i) => `<i class="${c}" style="--d:${Math.min(i * 3, 1600)}ms"></i>`).join('');
  }

  /* 부록 · 웨이퍼맵을 고르면 특징(밀도·투영·형태)을 실제로 계산해 보여 줌 */
  function waferGrid(type, n = 26) {
    const test = WM[type][1], g = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const x = (i + .5) / n * 2 - 1, y = (j + .5) / n * 2 - 1, r = Math.hypot(x, y);
      if (r > .94) { g.push(-1); continue; }
      const a = Math.atan2(y, x) + Math.PI, h = Math.abs((Math.sin(i * 12.9898 + j * 78.233 + type.length) * 43758.5453) % 1);
      g.push(test(x, y, r, a, h) ? 1 : 0);
    }
    return g;
  }
  function initWmx(root) {
    const pick = t => {
      drawWafer($('.wmx-map', root), t);
      $('.wmx-name', root).textContent = t; $('.wmx-name2', root).textContent = t;
      $$('.wmx-pick .wm-thumb', root).forEach(b => b.setAttribute('aria-pressed', b.dataset.wm === t));
      const n = 26, g = waferGrid(t, n);
      // 밀도: 중앙 1 + 고리 2 × 방위 6 = 13 영역
      const reg = Array.from({ length: 13 }, () => [0, 0]);
      g.forEach((v, k) => {
        if (v < 0) return;
        const i = Math.floor(k / n), j = k % n, x = (i + .5) / n * 2 - 1, y = (j + .5) / n * 2 - 1, r = Math.hypot(x, y);
        const sec = Math.floor(((Math.atan2(y, x) + Math.PI) / (2 * Math.PI)) * 6) % 6;
        const id = r < .33 ? 0 : (r < .66 ? 1 + sec : 7 + sec);
        reg[id][0] += v; reg[id][1]++;
      });
      $('.wmx-dens', root).innerHTML = reg.map(([d, c]) => { const v = c ? d / c : 0; return `<i style="--v:${v.toFixed(2)}" title="${Math.round(v * 100)}%"></i>`; }).join('');
      // 투영: 방향 40개로 불량을 투영했을 때의 최대 집중도
      const pts = [];
      for (let a = 0; a < 40; a++) {
        const th = a / 40 * Math.PI, bins = new Array(28).fill(0);
        g.forEach((v, k) => { if (v !== 1) return; const i = Math.floor(k / n), j = k % n; const x = i - n / 2, y = j - n / 2; const p = Math.round(x * Math.cos(th) + y * Math.sin(th) + 14); if (p >= 0 && p < 28) bins[p]++; });
        pts.push(Math.max(...bins));
      }
      const mx = Math.max(1, ...pts);
      $('.wmx-radon polyline', root).setAttribute('points', pts.map((v, a) => `${(a / 39 * 200).toFixed(1)},${(58 - v / mx * 54).toFixed(1)}`).join(' '));
      // 형태: 불량 칩 비율 · 가장자리 비율 · 중심 거리
      let def = 0, all = 0, edge = 0, rs = 0;
      g.forEach((v, k) => { if (v < 0) return; all++; if (v === 1) { def++; const i = Math.floor(k / n), j = k % n, r = Math.hypot((i + .5) / n * 2 - 1, (j + .5) / n * 2 - 1); rs += r; if (r > .8) edge++; } });
      $('.wmx-geo', root).innerHTML = `<span>불량 비율 <b>${Math.round(def / all * 100)}%</b></span><span>가장자리 쏠림 <b>${def ? Math.round(edge / def * 100) : 0}%</b></span><span>중심 거리 <b>${def ? (rs / def).toFixed(2) : '-'}</b></span>`;
    };
    $$('.wmx-pick .wm-thumb', root).forEach(b => {
      drawWafer($('canvas', b), b.dataset.wm);
      ['mouseenter', 'focus', 'click'].forEach(ev => b.addEventListener(ev, () => pick(b.dataset.wm)));
    });
    pick('Edge-Loc');
  }

  /* 부록 · 웨이퍼맵 합성 6단계 */
  function drawSynth(cv, k) {
    const d = Math.min(2, devicePixelRatio || 1), S = cv.clientWidth * d; if (!S) return;
    cv.width = cv.height = S;
    const ctx = cv.getContext('2d'), n = 28, c = S / 2, R = S * .46, gs = 2 * R / n;
    const g = waferGrid('Edge-Loc', n), tag = cv.parentElement.querySelector('.syn-tag');
    ctx.clearRect(0, 0, S, S);
    ctx.beginPath(); ctx.arc(c, c, R, 0, Math.PI * 2); ctx.fillStyle = '#0B2533'; ctx.fill();
    ctx.strokeStyle = k >= 0 ? '#3CDBE9' : 'rgba(60,219,233,.3)'; ctx.lineWidth = 2 * d; ctx.stroke();
    g.forEach((v, idx) => {
      if (v < 0) return;
      const i = Math.floor(idx / n), j = idx % n, x = (i + .5) / n * 2 - 1, y = (j + .5) / n * 2 - 1;
      const a = Math.atan2(y, x) + Math.PI, inZone = Math.hypot(x, y) > .68 && a > 2 && a < 3.6;
      let col = 'rgba(255,255,255,.04)';
      if (k >= 1 && inZone) col = 'rgba(245,184,65,.25)';                         // 02 밀도 결정: 영역 표시
      if (k >= 2 && inZone && v === 1) col = '#FF6B5E';                            // 03 모이는 영역에 불량
      const h = Math.abs((Math.sin(i * 3.1 + j * 7.7) * 9999) % 1);
      if (k >= 3 && !inZone && h < .05) col = '#FF6B5E';                            // 04 나머지 불량 흩뿌리기
      if (k >= 4 && col === 'rgba(255,255,255,.04)') col = 'rgba(60,219,233,.32)';  // 05 정상 칩
      if (k >= 4 && col === 'rgba(245,184,65,.25)') col = 'rgba(60,219,233,.32)';
      ctx.fillStyle = col; ctx.fillRect(c - R + i * gs + gs * .1, c - R + j * gs + gs * .1, gs * .8, gs * .8);
    });
    if (k >= 5) { ctx.strokeStyle = '#3CDBE9'; ctx.lineWidth = 6 * d; ctx.beginPath(); ctx.arc(c, c, R + 8 * d, 0, Math.PI * 2); ctx.stroke(); }
    if (tag) tag.textContent = ['영역 선택', '밀도 결정', '불량 영역 생성', '나머지 배치', '정상 칩 채움', 'WM 모델 입력 → Edge-Loc'][k];
  }

  function initWafermaps(root) {
    const big = $('.wm-big canvas', root), name = $('.wm-name', root), desc = $('.wm-desc', root);
    const pick = t => {
      drawWafer(big, t); name.textContent = t; desc.textContent = WM[t][0];
      $$('.wm-thumb', root).forEach(b => b.setAttribute('aria-pressed', b.dataset.wm === t));
    };
    $$('.wm-thumb', root).forEach(b => {
      drawWafer($('canvas', b), b.dataset.wm);
      ['mouseenter', 'focus', 'click'].forEach(ev => b.addEventListener(ev, () => pick(b.dataset.wm)));
    });
    pick('Edge-Loc');
  }

  /* 장면이 보일 때 한 번만 준비, 보일 때마다 재생 */
  const wafers = new Map();
  const timers = new Map();
  function onEnter(s) {
    GD.enter(s);
    $$('[data-count]', s).forEach(countUp);
    $$('canvas[data-wafer]', s).forEach(cv => {
      if (!wafers.has(cv)) wafers.set(cv, wafer(cv, JSON.parse(cv.dataset.wafer || '{}')));
      wafers.get(cv).start();
    });
    $$('[data-stall]', s).forEach(el => { if (!timers.has(el)) timers.set(el, stallTimer(el)); });
    if (s.id === 'explode' && !s.dataset.ready) { initExplode(s); s.dataset.ready = 1; }
    if (s.dataset.steps) { body.classList.contains('present') ? setStep(s, s._enterStep ?? 0) : autoplaySteps(s); s._enterStep = null; }
    $$('[data-type]', s).forEach(typeText);
    $$('video[data-bg]', s).forEach(v => { if (!reduced) v.play().catch(() => {}); });
    $$('canvas[data-share]', s).forEach(cv => { if (!shares.has(cv)) shares.set(cv, shareFlow(cv, s)); shares.get(cv).start(); });
    if (s.querySelector('.wm-gallery') && !s.dataset.wmReady) { initWafermaps(s); s.dataset.wmReady = 1; }
    $$('canvas[data-wm]', s).forEach(cv => drawWafer(cv, cv.dataset.wm));
    $$('.dotgrid', s).forEach(initDots);
    $$('[data-wmx]', s).forEach(r => { if (!r.dataset.ready) { initWmx(r); r.dataset.ready = 1; } });
    $$('canvas[data-synth]', s).forEach(cv => drawSynth(cv, s._step || 0));
    $$('[data-zoom]', s).forEach(z => zoomTo(z, s._step || 0));
    $$('animateMotion[begin="indefinite"]', s).forEach(a => { try { reduced ? null : setTimeout(() => a.beginElement(), 600); } catch (e) {} });
    $$('canvas[data-fab]', s).forEach(cv => { if (!floors.has(cv)) floors.set(cv, fabFloor(cv)); floors.get(cv).start(); });
    if (s.id === 'kingman') { if (!s.dataset.ready) { initKingman(s); s.dataset.ready = 1; } s._play(); }
  }
  function onLeave(s) {
    GD.leave(s);
    $$('canvas[data-wafer]', s).forEach(cv => wafers.get(cv)?.stop());
    $$('canvas[data-fab]', s).forEach(cv => floors.get(cv)?.stop());
    $$('video[data-bg], video[data-demo-video]', s).forEach(v => v.pause());
    $$('canvas[data-share]', s).forEach(cv => shares.get(cv)?.stop());
    if (s.dataset.steps) stopSteps(s);
  }

  /* =========================================================
     문서 모드: 스크롤에 따라 장면 재생, 막 진행 막대
     ========================================================= */
  const actbar = $('.actbar');
  const actCounts = ACTS.filter(a => a.id !== 'appendix').map(a => ({ ...a, scenes: deck.filter(s => s.dataset.act === a.id) }));
  actbar.innerHTML = actCounts.map(a => `<i style="--w:${a.scenes.length}" data-a="${a.id}"><b>${a.num} ${a.name}</b></i>`).join('');
  function paintActbar(idx) {
    actCounts.forEach(a => {
      const seg = actbar.querySelector(`[data-a="${a.id}"]`);
      const first = deck.indexOf(a.scenes[0]), n = a.scenes.length;
      const p = idx < first ? 0 : Math.min(1, (idx - first + 1) / n);
      seg.style.setProperty('--p', p);
    });
  }

  const io = new IntersectionObserver(entries => {
    if (body.classList.contains('present')) return;
    for (const en of entries) {
      if (en.isIntersecting) { en.target.classList.add('in'); onEnter(en.target); }
      else onLeave(en.target);
    }
  }, { threshold: 0.35 });
  all.forEach(s => io.observe(s));

  const navLinks = $$('.topnav a');
  const posIO = new IntersectionObserver(entries => {
    if (body.classList.contains('present')) return;
    for (const en of entries) if (en.isIntersecting) {
      const i = deck.indexOf(en.target);
      if (i >= 0) paintActbar(i);
      navLinks.forEach(a => a.dataset.actLink === en.target.dataset.act ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
    }
  }, { rootMargin: '-45% 0px -50% 0px' });
  all.forEach(s => posIO.observe(s));

  /* =========================================================
     발표 모드
     ========================================================= */
  function show(i) {
    const prev = deck[cur];
    cur = Math.max(0, Math.min(deck.length - 1, i));
    const s = deck[cur];
    if (prev && prev !== s) { prev.classList.remove('is-current', 'in'); onLeave(prev); $$('video', prev).forEach(v => v.pause()); }
    s.classList.add('is-current');
    s.classList.remove('in'); void s.offsetWidth;
    requestAnimationFrame(() => { s.classList.add('in'); onEnter(s); });
    history.replaceState(null, '', '#' + s.id);
    status.textContent = `${cur + 1} / ${deck.length} · ${s.getAttribute('aria-label') || ''}`;
    $('.hud-pos').textContent = `${String(cur + 1).padStart(2, '0')} / ${deck.length}`;
    paintActbar(cur);
    renderNotes();
    sendPresenter();
  }
  function renderNotes() {
    const s = deck[cur];
    $('.np-n', notesPanel).textContent = `· ${s.dataset.label || ''}`;
    const note = $('.np-body', notesPanel), state = GD.state(s);
    const key = s.id + ':' + (state?.index ?? 'all');
    if (note.dataset.key === key) return;
    note.dataset.key = key;
    if (state) { note.textContent = state.title + '\n\n' + state.note; note.style.whiteSpace = 'pre-wrap'; }
    else { note.innerHTML = $('.notes', s)?.innerHTML || '<em>노트 없음</em>'; note.style.whiteSpace = ''; }
    notesPanel.scrollTop = 0;
  }
  function enter(startAt) {
    if (body.classList.contains('present')) return;
    let i = startAt;
    if (i == null) {
      const mid = innerHeight / 2; let best = 0, bestD = Infinity;
      deck.forEach((s, k) => { const r = s.getBoundingClientRect(); const d = Math.abs(r.top + r.height / 2 - mid); if (d < bestD) { bestD = d; best = k; } });
      i = best;
    }
    all.forEach(s => { s.classList.remove('in'); onLeave(s); });
    body.classList.add('present');
    cur = i; show(i); pokeHud();
  }
  function exit() {
    if (!body.classList.contains('present')) return;
    const s = deck[cur];
    $$('video[data-demo-video]', s).forEach(v => v.pause());
    body.classList.remove('present', 'notes-open', 'hud-on');
    if ($('.arch-window', s)) setStep(s, 0);
    notesPanel.hidden = true;
    deck.forEach(x => x.classList.remove('is-current'));
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    history.replaceState(null, '', location.pathname + location.search);
    s.scrollIntoView({ block: 'center', behavior: 'instant' });
  }
  function toggleNotes() {
    const on = notesPanel.hidden;
    notesPanel.hidden = !on;
    body.classList.toggle('notes-open', on);
    $('[data-action="notes"]').setAttribute('aria-pressed', on);
  }
  function fullscreen() {
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.().catch(() => {});
  }
  function pokeHud() {
    body.classList.add('hud-on'); clearTimeout(hudTimer);
    hudTimer = setTimeout(() => body.classList.remove('hud-on'), 1800);
  }
  function openPresenter() {
    if (presenterWin && !presenterWin.closed) { presenterWin.focus(); return; }
    presenterWin = open(location.pathname + '?presenter', 'sifab-presenter', 'width=1280,height=820');
    if (!presenterWin) { status.textContent = '발표자 창이 차단되었습니다. 팝업을 허용하세요.'; return; }
    setTimeout(sendPresenter, 700);
  }
  function sendPresenter() {
    if (presenterWin && !presenterWin.closed) {
      const s = deck[cur];
      presenterWin.postMessage({sifab:'goto', i:cur, step:s._step||0, demo:GD.state(s)}, peerOrigin);
    }
  }
  function notifyDemo(s) {
    if (body.classList.contains('present') && deck[cur] === s) { renderNotes(); sendPresenter(); }
  }
  function activeVideo(cmd) {
    const s=deck[cur];
    if(GD.command(s,cmd))return true;
    const v=$('video:not([data-bg])',s);
    if(cmd==='toggle') {
      if(v){if(v.paused||v.ended){if(v.ended)v.currentTime=0;v.play().catch(()=>{});}else v.pause();return true;}
      const play=$('.play-btn',s);if(play){play.click();return true;}
    }
    if(cmd==='restart'&&v){v.pause();v.currentTime=0;return true;}
    return false;
  }

  function next(skip=false) {
    const s = deck[cur];
    if(skip){show(cur+1);return;}
    if(GD.command(s,'next'))return;
    if (s.dataset.steps && (s._step || 0) < +s.dataset.steps) { setStep(s, (s._step || 0) + 1); return; }
    show(cur + 1);
  }
  function prev(skip=false) {
    const s = deck[cur];
    if(skip){show(cur-1);return;}
    if(GD.command(s,'prev'))return;
    if (s.dataset.steps && (s._step || 0) > 0) { setStep(s, s._step - 1); return; }
    const p = deck[cur - 1];
    if (p && p.dataset.steps) p._enterStep = +p.dataset.steps;
    if(p && GD.state(p))p._demoLast=true;
    show(cur - 1);
  }
  const actions = { present: () => enter(), exit, next, prev, notes: toggleNotes, fullscreen, presenter: openPresenter };
  /* 부록 바로가기: 발표 중이면 그 장면으로 이동, 문서 모드면 스크롤 */
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-jump]');
    if (!a) return;
    e.preventDefault();
    const target = document.getElementById(a.dataset.jump);
    if (!target) return;
    if (body.classList.contains('present')) {
      const k = deck.indexOf(target);
      if (k >= 0) show(k);
    } else target.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
  });

  document.addEventListener('click', e => {
    const b = e.target.closest('[data-action]');
    if (b && actions[b.dataset.action]) { e.preventDefault(); actions[b.dataset.action](); }
    else if (body.classList.contains('present') && e.target.closest('.is-current .arch-window')) next();
  });
  addEventListener('message', e => {
    if (!isPeerOrigin(e) || !presenterWin || e.source !== presenterWin || !e.data) return;
    if(e.data.sifab==='ready'){sendPresenter();return;}
    if(e.data.sifab==='nav' && Number.isInteger(e.data.i)){body.classList.contains('present') ? show(e.data.i) : enter(e.data.i);return;}
    if(e.data.sifab!=='command'||!body.classList.contains('present'))return;
    const cmd=e.data.cmd;
    if(cmd==='next')next(); else if(cmd==='prev')prev(); else if(cmd==='next-scene')next(true); else if(cmd==='prev-scene')prev(true); else if(['toggle','restart','zoom'].includes(cmd))activeVideo(cmd);
  });

  document.addEventListener('keydown', e => {
    if (isPresenter) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key, presenting = body.classList.contains('present');
    const inRange = e.target.matches?.('input[type="range"]');
    // 담당 시연 재생 버튼과 영상 컨트롤의 기본 키 입력은 장면 이동보다 우선한다.
    if (e.target.closest?.('[data-demo-action],[data-demo-chapter]') && [' ', 'Enter'].includes(k)) return;
    // 영상에 포커스가 있을 때 Space/방향키는 네이티브 영상 제어에 맡긴다.
    if (e.target.matches?.('video[data-demo-video]') &&
        [' ', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End', 'Enter'].includes(k)) return;
    if ((k === 'p' || k === 'P' || k === 'ㅔ') && !inRange) { e.preventDefault(); presenting ? exit() : enter(); return; }
    if (!presenting) return;
    if (k==='g'||k==='G'||k==='ㅎ'){e.preventDefault();openPresenter();return;}
    if (['v','V','ㅍ','r','R','ㄱ','z','Z','ㅋ'].includes(k)) { const cmd=['v','V','ㅍ'].includes(k)?'toggle':['r','R','ㄱ'].includes(k)?'restart':'zoom'; if(activeVideo(cmd))e.preventDefault(); return; }
    if(e.shiftKey&&['ArrowRight','ArrowDown','PageDown','ArrowLeft','ArrowUp','PageUp'].includes(k)){e.preventDefault();['ArrowRight','ArrowDown','PageDown'].includes(k)?next(true):prev(true);return;}
    if (inRange && ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(k)) return; // 슬라이더 조작 우선
    if (/^[0-9]$/.test(k)) {
      jumpBuf += k; const j = $('.jump'); j.hidden = false; j.textContent = jumpBuf;
      clearTimeout(jumpTimer); jumpTimer = setTimeout(() => { jumpBuf = ''; j.hidden = true; }, 2000);
      return;
    }
    switch (k) {
      case 'Enter': if (jumpBuf) { show(+jumpBuf - 1); jumpBuf = ''; $('.jump').hidden = true; e.preventDefault(); } break;
      case 'ArrowRight': case 'ArrowDown': case 'PageDown': case ' ': e.preventDefault(); next(); break;
      case 'ArrowLeft': case 'ArrowUp': case 'PageUp': e.preventDefault(); prev(); break;
      case 'Home': e.preventDefault(); show(0); break;
      case 'End': e.preventDefault(); show(deck.length - 1); break;
      case 'f': case 'F': case 'ㄹ': fullscreen(); break;
      case 'n': case 'N': case 'ㅜ': toggleNotes(); break;
      case 'Escape': if (!document.fullscreenElement) exit(); break;
    }
  });
  addEventListener('mousemove', () => body.classList.contains('present') && pokeHud(), { passive: true });

  /* Guided demo scenes initialize once; presenter clones never play a second video. */
  if(!isPresenter) all.forEach(s=>GD.init(s,notifyDemo));

  /* 영상: 버튼을 눌러야 내려받음 */
  document.addEventListener('click', e => {
    const btn = e.target.closest('.play-btn');
    if (!btn) return;
    const frame = btn.closest('.media-frame');
    const v = document.createElement('video');
    v.src = btn.dataset.src; v.controls = true; v.autoplay = true; v.playsInline = true;
    v.setAttribute('aria-label', btn.dataset.label || '영상');
    v.addEventListener('error', () => frame.insertAdjacentHTML('beforeend', '<p class="media-err" role="alert">영상을 불러오지 못했습니다. 파일 경로를 확인하세요.</p>'));
    frame.querySelector('img')?.remove();
    btn.replaceWith(v); v.focus();
  });

  /* =========================================================
     발표자 창
     ========================================================= */
  if (isPresenter) {
    body.classList.add('presenter');
    document.title = '발표자 창 — Si:FAB';
    const pv = document.createElement('div');
    pv.className = 'presenter-view pv-prompter';
    pv.innerHTML = `<div class="pv-meta"><span class="pv-pos"></span><span class="pv-clock">00:00</span>
      <button type="button" data-pv="prev">← 이전</button><button type="button" data-pv="next">다음 →</button>
      <button type="button" data-pv="toggle">영상 V</button><button type="button" data-pv="restart">처음 R</button><button type="button" data-pv="zoom">확대 Z</button>
      <button type="button" data-pv="mode" aria-pressed="true">프롬프터 T</button>
      <button type="button" data-pv="smaller">A−</button><button type="button" data-pv="larger">A+</button>
      <button type="button" data-pv="mirror" aria-pressed="false">좌우 반전 M</button><button type="button" data-pv="full">전체 화면 F</button>
      <button type="button" data-pv="reset">타이머 초기화</button></div>
      <div class="pv-cur"><div class="pv-label">NOW</div></div><div class="pv-next"><div class="pv-label">NEXT</div></div>
      <div class="pv-notes" tabindex="0" aria-live="off"></div>`;
    body.appendChild(pv);
    let t0 = Date.now(), pi = 0, pstep=-1, pnote='', psize=38, linked=false;
    const note = $('.pv-notes',pv);
    pv.style.setProperty('--pv-size',psize+'px');
    setInterval(() => { const s = Math.floor((Date.now() - t0) / 1000); $('.pv-clock', pv).textContent = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; }, 500);
    const put = (box,s,step=0) => {
      $$('.scene',box).forEach(x=>x.remove());
      if(!s)return;
      const c=s.cloneNode(true);c.removeAttribute('id');c.classList.add('in');
      // Preview is only a miniature; avoid duplicating actual video requests or controls.
      $$('video',c).forEach(v=>{const text=document.createElement('div');text.textContent='실제 영상은 청중 화면에서 재생';text.style.cssText='display:grid;place-items:center;width:100%;height:100%;color:#8ddfe0;background:#08151e;font-size:calc(var(--u)*30)';v.replaceWith(text);});
      box.appendChild(c);if(c.dataset.steps)setStep(c,step);
    };
    const render = (i,step=0,demo=null) => {
      if(!Number.isInteger(i)||i<0||i>=deck.length)return;
      if(!linked || i!==pi || pstep!==step){put($('.pv-cur',pv),deck[i],step);put($('.pv-next',pv),deck[i+1]);}
      pi=i;pstep=step;
      $('.pv-pos',pv).textContent=(i+1)+' / '+deck.length+(demo?' · '+(demo.index+1)+'/'+demo.count+' · '+demo.time+'/'+demo.duration+(demo.playing?' ▶':' Ⅱ'):'');
      const key=i+':'+(demo?.index??'all');
      if(key!==pnote){
        pnote=key;note.replaceChildren();
        if(demo){const head=document.createElement('span');head.className='pv-cue';head.textContent=demo.title+(demo.next?'  · 다음: '+demo.next:'');note.append(head,document.createTextNode(demo.note));}
        else note.innerHTML=$('.notes',deck[i])?.innerHTML||'<em>노트 없음</em>';
        note.scrollTop=0;
      }
    };
    const cmd = command => { if(opener&&!opener.closed)opener.postMessage({sifab:'command',cmd:command},peerOrigin); };
    const mode = () => {
      const prompter = pv.classList.toggle('pv-prompter');
      $('[data-pv="mode"]', pv).setAttribute('aria-pressed', String(prompter));
      if (!prompter) $$('.arch-window', pv).forEach(frame => focusArchitecture(frame, frame.closest('.scene')._step || 0));
    };
    const mirror = () => {const b=pv.classList.toggle('pv-mirrored');$('[data-pv="mirror"]',pv).setAttribute('aria-pressed',String(b));};
    const font = delta => {psize=Math.max(18,Math.min(76,psize+delta));pv.style.setProperty('--pv-size',psize+'px');};
    const perform = a => {
      if(['prev','next','toggle','restart','zoom','next-scene','prev-scene'].includes(a))cmd(a);
      else if(a==='reset')t0=Date.now();else if(a==='mode')mode();else if(a==='mirror')mirror();else if(a==='larger')font(4);else if(a==='smaller')font(-4);else if(a==='full')fullscreen();
    };
    addEventListener('message',e=>{if(isPeerOrigin(e)&&e.source===opener&&e.data?.sifab==='goto'){render(e.data.i,e.data.step,e.data.demo);linked=true;}});
    pv.addEventListener('click',e=>{const b=e.target.closest('[data-pv]');if(b){perform(b.dataset.pv);b.blur();}});
    document.addEventListener('keydown',e=>{
      if(e.ctrlKey||e.metaKey||e.altKey)return;
      if(e.target.closest?.('button')&&[' ','Enter'].includes(e.key))return;
      const k=e.key;
      let a='';
      if(['ArrowRight','PageDown',' '].includes(k))a=e.shiftKey?'next-scene':'next';
      else if(['ArrowLeft','PageUp'].includes(k))a=e.shiftKey?'prev-scene':'prev';
      else if(['v','V','ㅍ'].includes(k))a='toggle';else if(['r','R','ㄱ'].includes(k))a='restart';else if(['z','Z','ㅋ'].includes(k))a='zoom';
      else if(['t','T','ㅅ'].includes(k))a='mode';else if(['m','M','ㅡ'].includes(k))a='mirror';else if(['f','F','ㄹ'].includes(k))a='full';
      else if(['+','='].includes(k))a='larger';else if(['-','_'].includes(k))a='smaller';
      if(a){e.preventDefault();perform(a);}
      else if(k==='ArrowDown'){e.preventDefault();note.scrollTop+=Math.max(60,psize*2);}
      else if(k==='ArrowUp'){e.preventDefault();note.scrollTop-=Math.max(60,psize*2);}
    },true);
    render(0);
    if(opener&&!opener.closed)opener.postMessage({sifab:'ready'},peerOrigin);
    else $('.pv-pos',pv).textContent='발표 화면에서 G 또는 발표자 창을 열어 연결하세요.';
    return;
  }

  const m = location.hash.match(/^#([\w-]+)$/);
  if (m) { const id=m[1]==='fabtimize'?'fabtimize-demo':m[1]; const k = deck.findIndex(s => s.id === id); if (k >= 0 && !id.startsWith('act-')) enter(k); }
})();

// 구간별 배속: <video data-speed="시작-끝:배속, ...">  (초 단위, 영상이 반복되면 매번 적용)
(() => {
  document.querySelectorAll('video[data-speed]').forEach(v => {
    const segs = v.dataset.speed.split(',').map(s => s.trim().match(/^([\d.]+)-([\d.]+):([\d.]+)$/)).filter(Boolean).map(m => [+m[1], +m[2], +m[3]]);
    const apply = () => {
      const t = v.currentTime, seg = segs.find(([a, b]) => t >= a && t < b), r = seg ? seg[2] : 1;
      if (v.playbackRate !== r) v.playbackRate = r;
    };
    ['timeupdate', 'seeked', 'play'].forEach(ev => v.addEventListener(ev, apply));
    setInterval(() => { if (!v.paused) apply(); }, 100);
  });
})();
