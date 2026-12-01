/* Real MP4-guided chapters; original recordings stay untouched. */
(() => {
  'use strict';
  const states = new Map();
  const cuesById = window.SIFAB_DEMO_CUES || {};
  const fmt = t => { t = Math.max(0, Math.floor(Number(t) || 0)); return String(Math.floor(t / 60)).padStart(2,'0') + ':' + String(t % 60).padStart(2,'0'); };
  const get = s => states.get(s);
  const q = (el, sel) => el.querySelector(sel);
  const qa = (el, sel) => Array.from(el.querySelectorAll(sel));
  function indexAt(d,t) {
    let i = d.cues.findIndex(c => c.at >= 0);
    for (let j = i; j < d.cues.length; j++) if (d.cues[j].at <= t + .03) i = j;
    return i;
  }
  function boundsOf(boxes) {
    const valid=boxes.filter(b=>Array.isArray(b)&&b.length===4);
    if(!valid.length)return [0,0,1,1];
    const x=Math.max(0,Math.min(...valid.map(b=>b[0]))),y=Math.max(0,Math.min(...valid.map(b=>b[1])));
    const r=Math.min(1,Math.max(...valid.map(b=>b[0]+b[2]))),b=Math.min(1,Math.max(...valid.map(b=>b[1]+b[3])));
    return [x,y,r-x,b-y];
  }
  function layout(d) {
    const cw=d.viewport.clientWidth,ch=d.viewport.clientHeight,v=d.video;
    const w=v.videoWidth,h=v.videoHeight;
    if(!cw||!ch||!w||!h)return;
    const c=d.cues[d.idx];
    // Moving or arbitrary paused frames must not use annotations calibrated for a different frame.
    const exact=v.paused&&!v.seeking&&Math.abs(v.currentTime-Math.max(0,c.at))<.85;
    const box=d.zoom&&!c.intro&&exact?c.box:null;
    const fit=Math.min(cw/w,ch/h);
    const pad=Math.max(5,Math.min(cw,ch)*.024);
    let scale=Math.min((cw-2*pad)/w,(ch-2*pad)/h),tx,ty;
    const f=box?boundsOf([box,c.focus]):[0,0,1,1];
    const [fx,fy,fw,fh]=f;
    if(box){
      scale=Math.min(fit*3.2,(cw-2*pad)/(fw*w),(ch-2*pad)/(fh*h));
    }
    const W=w*scale,H=h*scale;
    const clamp=(n,l,r)=>Math.max(l,Math.min(r,n));
    function position(n,size,lo,span){
      const l=pad-lo*size,r=n-pad-(lo+span)*size;
      const centered=n/2-(lo+span/2)*size;
      // Prefer covering the viewport where feasible without sacrificing the protected target.
      const a=Math.max(l,Math.min(0,n-size)),b=Math.min(r,Math.max(0,n-size));
      return a<=b?clamp(centered,a,b):clamp(centered,l,r);
    }
    tx=position(cw,W,fx,fw);ty=position(ch,H,fy,fh);
    Object.assign(d.plane.style,{width:w+'px',height:h+'px',transform:'translate('+tx+'px,'+ty+'px) scale('+scale+')'});
    if(box){
      const [x,y,bw,bh]=box;
      Object.assign(d.highlight.style,{left:x*100+'%',top:y*100+'%',width:bw*100+'%',height:bh*100+'%',borderWidth:(2.4/scale)+'px'});
      d.highlight.hidden=false;d.highlight.classList.toggle('sig',c.tone==='sig');d.highlight.classList.add('on');
    }else{d.highlight.hidden=true;d.highlight.classList.remove('on');}
    d.frame.dataset.focusState=box?'verified-frame':c.intro?'intro':'full';
  }
  function refreshTime(d,force=false) {
    const v=d.video;
    const dur=Number.isFinite(v.duration)?v.duration:0, t=v.currentTime||0;
    d.time.textContent=fmt(t)+' / '+fmt(dur);
    if (dur>0) { d.seek.max=dur; d.seek.value=Math.min(t,dur); }
    const tick=Math.floor(t*2);
    if(force||tick!==d.lastTick){d.lastTick=tick;d.notify(d.s);}
  }
  function render(d,force=false) {
    const c=d.cues[d.idx], v=d.video;
    d.count.textContent=c.label||('CHAPTER '+String(d.idx+1).padStart(2,'0'));
    d.title.textContent=c.title; d.caption.textContent=c.short;
    d.card.classList.toggle('is-signal',c.tone==='sig');
    d.frame.classList.toggle('is-intro',!!c.intro);
    if(d.intro)d.intro.hidden=!c.intro;
    d.seek.disabled=!!c.intro;
    d.frame.querySelector('[data-demo-action="zoom"]').setAttribute('aria-pressed',String(d.zoom));
    qa(d.list,'button').forEach((b,i)=>{b.setAttribute('aria-current',String(i===d.idx));b.setAttribute('aria-pressed',String(i===d.idx));});
    d.toggle.textContent=c.intro?'▶ 영상 시작 V':v.ended?'↺ 다시 재생 V':v.paused?'▶ 재생 V':'Ⅱ 일시정지 V';
    d.toggle.setAttribute('aria-pressed',String(!v.paused));
    d.status.textContent=c.intro?'→ 또는 V 시연 시작':v.ended?'시연 종료 · → 다음 장면':v.paused?'← → 단계 이동 · V 재생':'재생 중 · V 일시정지';
    layout(d); refreshTime(d,force);
  }
  function seek(d,t) {
    d.pending=t;
    if(d.video.readyState>=1){try{d.video.currentTime=Math.min(t,Math.max(0,d.video.duration-.04));d.pending=null;}catch(_){}}
  }
  function go(d,i,force=true) {
    if(i<0||i>=d.cues.length)return false;
    d.video.pause(); d.idx=i; const c=d.cues[i]; seek(d,Math.max(0,c.at)); render(d,force); return true;
  }
  function play(d) {
    if(d.cues[d.idx].intro)go(d,indexAt(d,0));
    if(d.video.ended){go(d,indexAt(d,0));}
    d.video.play().catch(()=>{d.status.textContent='영상 재생 실패 · 파일 또는 브라우저 확인';});
  }
  function command(s,cmd) {
    const d=get(s); if(!d)return false;
    if(cmd==='next')return go(d,d.idx+1);
    if(cmd==='prev')return go(d,d.idx-1);
    if(cmd==='last')return go(d,d.cues.length-1);
    if(cmd==='first')return go(d,0);
    if(cmd==='toggle'){if(d.video.paused||d.video.ended)play(d);else d.video.pause();return true;}
    if(cmd==='restart'){go(d,indexAt(d,0));return true;}
    if(cmd==='zoom'){d.zoom=!d.zoom;render(d,true);return true;}
    return false;
  }
  function init(s,notify) {
    const f=q(s,'[data-demo-id]'), cues=cuesById[s.id];
    if(!f||!Array.isArray(cues)||!cues.length)return;
    const d={s,frame:f,cues,idx:0,zoom:true,pending:Math.max(0,cues[0].at),notify,video:q(f,'video'),viewport:q(f,'[data-demo-viewport]'),plane:q(f,'[data-demo-plane]'),highlight:q(f,'[data-demo-highlight]'),intro:q(f,'[data-demo-intro]'),card:q(f,'[data-demo-card]'),count:q(f,'[data-demo-count]'),title:q(f,'[data-demo-title]'),caption:q(f,'[data-demo-caption]'),list:q(f,'[data-demo-chapters]'),toggle:q(f,'[data-demo-toggle]'),time:q(f,'[data-demo-time]'),seek:q(f,'[data-demo-seek]'),status:q(f,'[data-demo-status]'),lastTick:-1};
    states.set(s,d);
    cues.forEach((c,i)=>{const b=document.createElement('button');b.type='button';b.dataset.demoChapter=i;b.setAttribute('aria-label',(c.intro?'소개':fmt(c.at))+' '+c.title);b.title=c.title;b.textContent=c.intro?'·':(i===0?'·':String(i));d.list.append(b);});
    f.addEventListener('click',e=>{const b=e.target.closest('[data-demo-action],[data-demo-chapter]');if(!b)return;if(b.dataset.demoChapter!==undefined)go(d,+b.dataset.demoChapter);else command(s,b.dataset.demoAction);b.blur();});
    d.seek.addEventListener('input',()=>{d.video.pause();const t=+d.seek.value;d.idx=indexAt(d,t);seek(d,t);render(d,true);});
    d.video.addEventListener('loadedmetadata',()=>{if(d.pending!==null)seek(d,d.pending);render(d,true);});
    d.video.addEventListener('timeupdate',()=>{if(!d.video.paused){const i=indexAt(d,d.video.currentTime);if(i!==d.idx){d.idx=i;render(d,true);return;}}refreshTime(d);});
    ['play','pause','ended','seeking','seeked'].forEach(e=>d.video.addEventListener(e,()=>render(d,true)));
    const err=()=>{d.status.textContent='영상 파일을 읽지 못했습니다. 원본 MP4로 진행하세요.';};
    d.video.addEventListener('error',err);q(d.video,'source')?.addEventListener('error',err);
    new ResizeObserver(()=>layout(d)).observe(d.viewport);
    render(d,true);
  }
  function state(s) {
    const d=get(s); if(!d)return null;
    const c=d.cues[d.idx];return {index:d.idx,count:d.cues.length,title:c.title,note:c.note,time:fmt(d.video.currentTime),duration:fmt(d.video.duration),playing:!d.video.paused,zoom:d.zoom,intro:!!c.intro,next:d.cues[d.idx+1]?.title||''};
  }
  window.SiFabDemo={init,command,state,enter:s=>{const d=get(s);if(d){if(s._demoLast){s._demoLast=false;go(d,d.cues.length-1);}else render(d,true);}},leave:s=>{const d=get(s);if(d)d.video.pause();}};
})();
