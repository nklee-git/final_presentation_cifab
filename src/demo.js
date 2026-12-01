/* Continuous MP4 playback: calibrated time-based camera motion and outside-target corner emphasis.
 * All motion is a pure function of currentTime, so pause/seek/replay stay consistent.
 */
(() => {
  'use strict';
  const states=new Map(),cuesById=window.SIFAB_DEMO_CUES||{},tracks=window.SIFAB_FOCUS_TRACKS||{};
  const q=(el,sel)=>el.querySelector(sel),qa=(el,sel)=>Array.from(el.querySelectorAll(sel));
  const fmt=t=>{t=Math.max(0,Math.floor(Number(t)||0));return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');};
  const clamp=(x,l,r)=>Math.max(l,Math.min(r,x));
  const ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x);};
  const indexAt=(d,t)=>{let i=d.cues.findIndex(c=>c.at>=0);for(let j=i;j<d.cues.length;j++)if(d.cues[j].at<=t+.025)i=j;return i;};
  function camera(d){
    const v=d.video,cw=d.viewport.clientWidth,ch=d.viewport.clientHeight,w=v.videoWidth,h=v.videoHeight;
    if(!cw||!ch||!w||!h)return;
    const pad=Math.max(4,Math.min(cw,ch)*.018),W=cw-pad*2,H=ch-pad*2,fit=Math.min(W/w,H/h);
    const t=v.currentTime;
    const k=d.zoom&&!d.introActive&&!v.seeking?d.track.find(x=>t>=x.start&&t<x.end):null;
    let blend=0,zoom=1,tx=(cw-w*fit)/2,ty=(ch-h*fit)/2;
    if(k){
      blend=Math.min(ease((t-k.start)/k.fade),ease((k.end-t)/k.fade));
      const [x,y,rw,rh]=k.rect;
      const z=Math.max(1,Math.min(k.maxZoom,W/(w*fit*rw),H/(h*fit*rh)));
      const dw=w*fit*z,dh=h*fit*z;
      // Keep the region fully inside the safe video viewport; avoid stretching or clipping the focus.
      const pos=(size,n,lo,len)=>{
        const l=pad-lo*size,r=n-pad-(lo+len)*size,center=n/2-(lo+len/2)*size;
        const a=Math.max(l,Math.min(0,n-size)),b=Math.min(r,Math.max(0,n-size));
        if(a<=b)return clamp(center,a,b);
        // For the added bottom evidence detail only, minimize unavoidable letterboxing.
        // Keep the exact visible evidence inside its safe margin, rather than centering it against empty space.
        if(d.s.id==='agent-demo'&&k.start===83){
          const coverMin=Math.min(0,n-size),coverMax=Math.max(0,n-size);
          if(r<coverMin)return r;
          if(l>coverMax)return l;
        }
        return clamp(center,l,r);
      };
      const dx=pos(dw,cw,x,rw),dy=pos(dh,ch,y,rh);
      tx+=(dx-tx)*blend;ty+=(dy-ty)*blend;zoom+=(z-1)*blend;
    }
    const scale=fit*zoom;
    d.plane.style.width=w+'px';d.plane.style.height=h+'px';
    d.plane.style.transform='translate('+tx+'px,'+ty+'px) scale('+scale+')';
    d.frame.dataset.cameraZoom=zoom.toFixed(4);
    d.frame.dataset.focusState=blend>.02?'focus':'full';
    d.frame.dataset.focusIndex=k?String(d.track.indexOf(k)):'';
    // The frame and ring use the same transform. No text is placed over the footage.
    const spot=d.spot,ring=d.ring;
    if(k&&k.spotlight&&blend>.02){
      const [x,y,rw,rh]=k.highlight||k.rect;
      const left=tx+x*w*scale,top=ty+y*h*scale,right=left+rw*w*scale,bottom=top+rh*h*scale;
      // Expand outside the target. Bounds are clipped only in the surrounding padding.
      const gap=Math.max(3,Math.min(cw,ch)*.009),l=Math.max(2,left-gap),tt=Math.max(2,top-gap),r=Math.min(cw-2,right+gap),bb=Math.min(ch-2,bottom+gap);
      const cx=(left+right)/2,cy=(top+bottom)/2;
      const rx=Math.max(16,(right-left)*.77),ry=Math.max(16,(bottom-top)*.77);
      spot.style.background='radial-gradient(ellipse '+rx+'px '+ry+'px at '+cx+'px '+cy+'px, transparent 0%, transparent 93%, rgba(4,8,12,'+(k.spotlight*blend).toFixed(4)+') 145%)';
      spot.hidden=false;spot.dataset.active='true';
      if(ring){Object.assign(ring.style,{left:l+'px',top:tt+'px',width:(r-l)+'px',height:(bb-tt)+'px',opacity:String(blend)});ring.style.setProperty('--corner',Math.max(8,Math.min(25,(r-l)*.22,(bb-tt)*.38))+'px');ring.dataset.accent=k.accent||'cyan';ring.hidden=false;}
    }else{
      if(spot){spot.hidden=true;spot.dataset.active='false';spot.style.background='none';}
      if(ring)ring.hidden=true;
    }
    d.card.classList.toggle('is-focus',blend>.02);
  }
  function stopTick(d){if(d.raf){cancelAnimationFrame(d.raf);d.raf=0;}}
  function tick(d){
    d.raf=0;if(d.video.paused||d.video.ended||d.introActive)return;
    const i=indexAt(d,d.video.currentTime);
    if(i!==d.idx){d.idx=i;render(d,true);}else{camera(d);clock(d);}
    d.raf=requestAnimationFrame(()=>tick(d));
  }
  function clock(d,force=false){
    const v=d.video,t=v.currentTime||0,dur=Number.isFinite(v.duration)?v.duration:d.duration;
    d.time.textContent=d.introActive?'INTRO':fmt(t)+' / '+fmt(dur);
    d.seek.max=dur;d.seek.value=Math.min(t,dur);
    const n=Math.floor(t*2);
    if(force||n!==d.lastTick){d.lastTick=n;d.notify(d.s);}
  }
  function render(d,force=false){
    const v=d.video,c=d.cues[d.idx];
    d.frame.classList.toggle('is-intro',d.introActive);
    if(d.intro){d.intro.hidden=!d.introActive;d.intro.dataset.introStage=String(d.idx);}
    d.start.hidden=d.introActive||d.started||!v.paused||v.ended;
    d.count.textContent=c.label||'DEMO';d.title.textContent=c.title;d.caption.textContent=c.short;
    d.card.classList.toggle('is-signal',c.tone==='sig');
    qa(d.list,'button').forEach((b,i)=>{b.setAttribute('aria-current',String(i===d.idx));b.setAttribute('aria-pressed',String(i===d.idx));});
    d.toggle.textContent=d.introActive?'▶ 영상 시작 V':v.ended?'↺ 다시 재생 V':v.paused?'▶ 재생 V':'Ⅱ 정지 V';
    d.toggle.setAttribute('aria-pressed',String(!v.paused));
    d.zoomButton.textContent=d.zoom?'확대 Z':'전체 Z';d.zoomButton.setAttribute('aria-pressed',String(d.zoom));
    d.seek.disabled=d.introActive;
    d.status.textContent=d.introActive?'V 또는 → 영상 시작':v.ended?'영상 종료 · → 다음 장면':v.paused?'V 재생 · Z 확대 전환':'V 일시정지 · Z 확대 전환';
    camera(d);clock(d,force);
  }
  function seek(d,t){
    d.pending=t;
    if(d.video.readyState>=1){d.video.currentTime=clamp(t,0,Math.max(0,d.video.duration-.04));d.pending=null;}
  }
  function go(d,i,resume=false){
    if(i<0||i>=d.cues.length)return false;
    const v=d.video;v.pause();stopTick(d);
    d.idx=i;d.introActive=!!d.cues[i].intro;d.started=!d.introActive&&(d.started||i>0);
    seek(d,Math.max(0,d.cues[i].at));render(d,true);
    if(resume&&!d.introActive)play(d);return true;
  }
  function play(d){
    if(d.introActive)go(d,indexAt(d,0));
    if(d.video.ended)go(d,indexAt(d,0));
    d.started=true;render(d,true);
    d.video.play().catch(()=>{d.status.textContent='영상 재생 실패 · V 또는 재생 버튼으로 다시 시도';d.started=false;render(d,true);});
  }
  function command(s,cmd){
    const d=states.get(s);if(!d)return false;
    if(cmd==='next'){if(d.introActive){if(d.cues[d.idx+1]?.intro)return go(d,d.idx+1);play(d);return true;}if(d.video.ended)return false;return go(d,d.idx+1,!d.video.paused);}
    if(cmd==='prev')return go(d,d.idx-1,!d.video.paused);
    if(cmd==='last')return go(d,d.cues.length-1);
    if(cmd==='first'||cmd==='restart'){d.started=false;return go(d,0);}
    if(cmd==='toggle'){if(d.video.paused||d.video.ended)play(d);else d.video.pause();return true;}
    if(cmd==='zoom'){d.zoom=!d.zoom;render(d,true);return true;}
    return false;
  }
  function init(s,notify){
    const f=q(s,'[data-demo-id]'),cues=cuesById[s.id],track=tracks[s.id];
    if(!f||!cues||!track){
      // Reuse the team's native step engine for only the three owned non-video scenes.
      if(['agent','act-future','bmpm'].includes(s.id)&&cues&&s.dataset.steps)new MutationObserver(()=>notify(s)).observe(s,{attributes:true,attributeFilter:['data-curstep']});
      return;
    }
    const d={s,frame:f,cues,track,idx:0,zoom:true,introActive:!!cues[0].intro,started:false,pending:0,raf:0,duration:s.id==='agent-demo'?169.77:70.93,lastTick:-1,notify,
      video:q(f,'video'),viewport:q(f,'[data-demo-viewport]'),plane:q(f,'[data-demo-plane]'),intro:q(f,'[data-demo-intro]'),start:q(f,'[data-demo-start]'),spot:q(f,'[data-demo-spotlight]'),ring:q(f,'[data-demo-focus-ring]'),card:q(f,'[data-demo-card]'),count:q(f,'[data-demo-count]'),title:q(f,'[data-demo-title]'),caption:q(f,'[data-demo-caption]'),list:q(f,'[data-demo-chapters]'),toggle:q(f,'[data-demo-toggle]'),time:q(f,'[data-demo-time]'),seek:q(f,'[data-demo-seek]'),zoomButton:q(f,'[data-demo-action="zoom"]'),status:q(f,'[data-demo-status]')};
    states.set(s,d);
    cues.forEach((c,i)=>{const b=document.createElement('button');b.type='button';b.dataset.demoChapter=i;b.setAttribute('aria-label',(c.intro?'소개':fmt(c.at))+' '+c.title);b.title=c.title;b.textContent=i===0?'·':String(i);d.list.append(b);});
    f.addEventListener('click',e=>{const b=e.target.closest('[data-demo-action],[data-demo-chapter]');if(!b)return;if(b.dataset.demoChapter!==undefined)go(d,+b.dataset.demoChapter,!d.video.paused);else command(s,b.dataset.demoAction);b.blur();});
    d.viewport.addEventListener('click',()=>{command(s,'toggle');});
    d.seek.addEventListener('input',()=>{const t=+d.seek.value;d.introActive=false;d.started=true;d.idx=indexAt(d,t);seek(d,t);render(d,true);});
    d.video.addEventListener('loadedmetadata',()=>{if(d.pending!==null)seek(d,d.pending);render(d,true);});
    d.video.addEventListener('play',()=>{d.started=true;stopTick(d);render(d,true);d.raf=requestAnimationFrame(()=>tick(d));});
    d.video.addEventListener('pause',()=>{stopTick(d);render(d,true);});
    d.video.addEventListener('ended',()=>{stopTick(d);render(d,true);});
    d.video.addEventListener('seeking',()=>camera(d));
    d.video.addEventListener('seeked',()=>{if(!d.introActive&&d.pending===null)d.idx=indexAt(d,d.video.currentTime);render(d,true);});
    d.video.addEventListener('error',()=>{stopTick(d);d.status.textContent='영상 파일을 읽을 수 없습니다. 원본 MP4를 확인하세요.';});
    new ResizeObserver(()=>camera(d)).observe(d.viewport);
    render(d,true);
  }
  function state(s){const d=states.get(s);if(!d){const cs=['agent','act-future','bmpm'].includes(s.id)?cuesById[s.id]:null;if(!cs)return null;const i=clamp(s._step||0,0,cs.length-1),c=cs[i];return {index:i,count:cs.length,title:c.title,note:c.note,time:'STEP '+(i+1),duration:String(cs.length),playing:false,next:cs[i+1]?.title||''};}const c=d.cues[d.idx];return {index:d.idx,count:d.cues.length,title:c.title,note:c.note,time:d.introActive?'INTRO':fmt(d.video.currentTime),duration:fmt(d.duration),playing:!d.video.paused,zoom:d.zoom,intro:d.introActive,next:d.cues[d.idx+1]?.title||''};}
  window.SiFabDemo={init,command,state,enter:s=>{const d=states.get(s);if(d){if(s._demoLast){s._demoLast=false;go(d,d.cues.length-1);}else render(d,true);}},leave:s=>{const d=states.get(s);if(d){d.video.pause();stopTick(d);}}};
})();
