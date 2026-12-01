/* Original screenshot storyboard. Only presenter-owned demo scenes use this engine.
 * No video request until the presenter deliberately presses V.
 */
(() => {
  'use strict';
  const states=new Map(), cuesById=window.SIFAB_DEMO_CUES||{}, stories=window.SIFAB_STORYBOARD||{};
  const q=(el,sel)=>el.querySelector(sel), qa=(el,sel)=>Array.from(el.querySelectorAll(sel));
  const fmt=t=>{t=Math.max(0,Math.floor(Number(t)||0));return String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0');};
  const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;};
  const indexAt=(d,t)=>{let i=d.cues.findIndex(c=>c.at>=0);for(let j=i;j<d.cues.length;j++)if(d.cues[j].at<=t+.03)i=j;return i;};
  function compose(content,story,full=false,animate=true){
    content.replaceChildren();
    if(!story||story.intro)return;
    const panels=full?[{label:'실제 녹화 원본 전체 화면',src:story.fullSrc}]:story.panels;
    const metrics=full?[]:story.metrics||[];
    const grid=el('div','sb-grid');
    if(animate)grid.classList.add('sb-enter');
    if(metrics.length&&panels.length===1)grid.classList.add('sb-with-metrics');
    if(story.quote&&!full)grid.classList.add('sb-with-quote');
    const frames=el('div','sb-frames');
    frames.style.gridTemplateColumns=panels.map((p,i)=>((!full&&story.weights?.[i])||1)+'fr').join(' ');
    for(const [i,p] of panels.entries()){
      const fig=el('figure','sb-panel');fig.style.setProperty('--sb-delay',String(i*100)+'ms');
      const cap=el('figcaption','sb-label',p.label);
      const pic=el('div','sb-picture');const img=el('img','sb-source');
      img.src=p.src;img.alt=p.label+' (실제 녹화 화면)';img.decoding='sync';img.draggable=false;
      pic.append(img);fig.append(cap,pic);frames.append(fig);
    }
    grid.append(frames);
    if(story.quote&&!full){const quote=el('blockquote','sb-quote');quote.append(el('span','sb-eyebrow','자연어 질문'),el('b','',story.quote));grid.append(quote);}
    if(metrics.length){
      const cards=el('div','sb-metrics');
      for(const [i,m] of metrics.entries()){
        const card=el('div','sb-metric'+(m.tone?' sb-'+m.tone:''));card.style.setProperty('--sb-delay',String(130+i*100)+'ms');
        card.append(el('strong','sb-value',m.value),el('span','sb-name',m.label));if(m.sub)card.append(el('small','sb-sub',m.sub));cards.append(card);
      }
      grid.append(cards);
    }
    content.append(grid);
  }
  function update(d,animate=false,force=false){
    const c=d.cues[d.idx],story=d.stories[d.idx],v=d.video;
    const intro=!!c.intro&&d.mode==='story';
    d.frame.dataset.mode=d.mode;d.frame.dataset.view=d.full?'full':'detail';
    d.frame.classList.toggle('is-intro',intro);
    if(d.intro)d.intro.hidden=!intro;
    d.storyBox.hidden=intro||d.mode!=='story';d.videoBox.hidden=d.mode!=='video';
    if(intro){d.storyBox.replaceChildren();d.rendered='';}
    const key=d.idx+':'+d.full;
    if(d.mode==='story'&&!intro&&key!==d.rendered){compose(d.storyBox,story,d.full,animate);d.rendered=key;}
    d.count.textContent=c.label||('CHAPTER '+String(d.idx+1).padStart(2,'0'));
    d.title.textContent=c.title;d.caption.textContent=c.short;
    d.card.classList.toggle('is-signal',c.tone==='sig');
    qa(d.list,'button').forEach((b,i)=>{b.setAttribute('aria-current',String(i===d.idx));b.setAttribute('aria-pressed',String(i===d.idx));});
    const zoom=q(d.frame,'[data-demo-action="zoom"]');zoom.textContent=d.full?'상세 Z':'전체 Z';zoom.setAttribute('aria-pressed',String(d.full));
    d.toggle.textContent=d.mode==='story'?'원본 영상 V':v.paused?'▶ 재생 V':'Ⅱ 정지 V';
    d.toggle.setAttribute('aria-pressed',String(d.mode==='video'&&!v.paused));
    d.seek.hidden=d.mode!=='video';d.seek.disabled=d.mode!=='video';
    const time=d.mode==='video'?v.currentTime:Math.max(0,c.at);
    if(Number.isFinite(v.duration)){d.seek.max=v.duration;d.seek.value=Math.min(v.currentTime,v.duration);}
    d.time.textContent=d.mode==='video'?fmt(time)+' / '+fmt(v.duration||d.duration):intro?'INTRO':'FRAME '+fmt(time);
    d.status.textContent=d.mode==='story'?'← → 시연 단계 · Z 전체/상세 · V 원본 영상':v.paused?'V 재생 · → 다음 애니메이션 단계':'V 정지 · → 애니메이션으로 복귀';
    const tick=Math.floor(time*2);
    if(force||tick!==d.lastTick){d.lastTick=tick;d.notify(d.s);}
  }
  function storyMode(d,i,animate=true){
    if(i<0||i>=d.cues.length)return false;
    d.mode='story';d.video.pause();d.idx=i;d.full=false;d.rendered='';
    update(d,animate,true);return true;
  }
  function play(d){
    const v=d.video;
    if(d.mode==='story'){
      if(d.cues[d.idx].intro)d.idx=indexAt(d,0);
      d.mode='video';
      d.pending=Math.max(0,d.cues[d.idx].at);
      if(!v.getAttribute('src')){v.src=v.dataset.src;v.load();}
      if(v.readyState>=1){v.currentTime=Math.min(d.pending,Math.max(0,v.duration-.04));d.pending=null;}
      update(d,false,true);
    }
    if(v.ended){v.currentTime=0;d.idx=indexAt(d,0);}
    v.play().catch(()=>{storyMode(d,d.idx,false);d.status.textContent='원본 영상 재생 실패 · 정적 시연으로 복귀했습니다.';});
  }
  function command(s,cmd){
    const d=states.get(s);if(!d)return false;
    if(cmd==='next')return storyMode(d,d.idx+1);
    if(cmd==='prev')return storyMode(d,d.idx-1);
    if(cmd==='last')return storyMode(d,d.cues.length-1,false);
    if(cmd==='first'||cmd==='restart')return storyMode(d,0);
    if(cmd==='toggle'){if(d.mode==='video'&&!d.video.paused)d.video.pause();else play(d);return true;}
    if(cmd==='zoom'){
      if(d.mode==='video')return storyMode(d,d.idx,false);
      if(!d.cues[d.idx].intro){d.full=!d.full;update(d,true,true);}return true;
    }
    return false;
  }
  function init(s,notify){
    const f=q(s,'[data-demo-id]'),cues=cuesById[s.id],ss=stories[s.id];
    if(!f||!cues||!ss||ss.length!==cues.length)return;
    const d={s,frame:f,cues,stories:ss,idx:0,mode:'story',full:false,rendered:'',duration:s.id==='agent-demo'?169.77:70.93,pending:null,notify,video:q(f,'video'),storyBox:q(f,'[data-storyboard-content]'),videoBox:q(f,'[data-storyboard-video]'),intro:q(f,'[data-demo-intro]'),card:q(f,'[data-demo-card]'),count:q(f,'[data-demo-count]'),title:q(f,'[data-demo-title]'),caption:q(f,'[data-demo-caption]'),list:q(f,'[data-demo-chapters]'),toggle:q(f,'[data-demo-toggle]'),time:q(f,'[data-demo-time]'),seek:q(f,'[data-demo-seek]'),status:q(f,'[data-demo-status]'),lastTick:-1};
    states.set(s,d);
    cues.forEach((c,i)=>{const b=el('button','',i===0?'·':String(i));b.type='button';b.dataset.demoChapter=i;b.setAttribute('aria-label',(c.intro?'소개':fmt(c.at))+' '+c.title);b.title=c.title;d.list.append(b);});
    f.addEventListener('click',e=>{const b=e.target.closest('[data-demo-action],[data-demo-chapter]');if(!b)return;if(b.dataset.demoChapter!==undefined)storyMode(d,+b.dataset.demoChapter);else command(s,b.dataset.demoAction);b.blur();});
    d.seek.addEventListener('input',()=>{if(d.mode==='video'){d.video.pause();d.video.currentTime=+d.seek.value;d.idx=indexAt(d,d.video.currentTime);update(d,false,true);}});
    d.video.addEventListener('loadedmetadata',()=>{if(d.pending!==null&&d.mode==='video'){d.video.currentTime=Math.min(d.pending,Math.max(0,d.video.duration-.04));d.pending=null;}update(d,false,true);});
    d.video.addEventListener('timeupdate',()=>{if(d.mode==='video'&&d.pending===null){d.idx=indexAt(d,d.video.currentTime);update(d);}});
    ['play','pause','ended','seeked'].forEach(e=>d.video.addEventListener(e,()=>{if(d.mode==='video')update(d,false,true);}));
    d.video.addEventListener('error',()=>{if(d.mode==='video'){storyMode(d,d.idx,false);d.status.textContent='원본 영상 오류 · 정적 시연으로 복귀';}});
    update(d,false,true);
  }
  function state(s){const d=states.get(s);if(!d)return null;const c=d.cues[d.idx];return {index:d.idx,count:d.cues.length,title:c.title,note:c.note,time:c.intro?'INTRO':fmt(d.mode==='video'?d.video.currentTime:c.at),duration:fmt(d.duration),playing:d.mode==='video'&&!d.video.paused,zoom:!d.full,intro:!!c.intro,mode:d.mode,next:d.cues[d.idx+1]?.title||''};}
  function preview(clone,id,idx=0){
    const cues=cuesById[id],ss=stories[id],f=q(clone,'[data-demo-id]');if(!cues||!ss||!f)return;
    const c=cues[idx]||cues[0],story=ss[idx]||ss[0],intro=q(f,'[data-demo-intro]');
    f.dataset.mode='story';f.classList.toggle('is-intro',!!c.intro);
    if(intro)intro.hidden=!c.intro;
    const content=q(f,'[data-storyboard-content]');content.hidden=!!c.intro;q(f,'[data-storyboard-video]').hidden=true;
    if(!c.intro)compose(content,story,false,false);
    q(f,'[data-demo-count]').textContent=c.label||'DEMO';q(f,'[data-demo-title]').textContent=c.title;q(f,'[data-demo-caption]').textContent=c.short;
  }
  window.SiFabDemo={init,command,state,preview,enter:s=>{const d=states.get(s);if(d){if(s._demoLast){s._demoLast=false;storyMode(d,d.cues.length-1,false);}else storyMode(d,d.idx,false);}},leave:s=>{const d=states.get(s);if(d){d.mode='story';d.video.pause();d.pending=null;d.rendered='';update(d,false,true);}}};
})();
