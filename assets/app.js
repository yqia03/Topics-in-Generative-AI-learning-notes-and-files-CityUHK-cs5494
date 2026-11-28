(() => {
  "use strict";
  const doc = document, root = doc.documentElement;
  const key = 'cs5494:theme';
  function read(k) { try { return localStorage.getItem(k); } catch { return null; } }
  function save(k,v) { try { localStorage.setItem(k,v); } catch {} }
  const media = matchMedia('(prefers-color-scheme: dark)');
  let preference = read(key);
  function apply() { root.dataset.theme = preference || (media.matches?'dark':'light'); }
  apply(); media.addEventListener('change',apply);
  doc.getElementById('theme').addEventListener('click',() => {
    preference = root.dataset.theme === 'dark'?'light':'dark';
    save(key,preference); apply();
  });
  for (const button of doc.querySelectorAll('[data-show]')) {
    const panel = doc.getElementById(button.dataset.show);
    button.addEventListener('click',() => {
      panel.showModal();
      if (panel.id === 'search') doc.getElementById('query').focus();
    });
    panel.querySelector('[data-close]').addEventListener('click',()=>panel.close());
    panel.addEventListener('click',event=>{
      if (event.target.closest('a')) { panel.close(); return; }
      if (event.target !== panel) return;
      const rect = panel.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) panel.close();
    });
  }
  const input = doc.getElementById('query');
  const results = doc.getElementById('results');
  const status = doc.getElementById('search-status');
  function tidy(v) { return v.normalize('NFKC').toLocaleLowerCase().trim(); }
  input.addEventListener('input',() => {
    const needle = tidy(input.value), words = needle.split(/\s+/).filter(Boolean);
    results.replaceChildren();
    if (!needle) { status.textContent='输入后开始搜索'; return; }
    const chapters = (window.CS5494_SEARCH || []).map(item => {
      const head = tidy(item.title), body = tidy((item.aliases || "")+" "+item.text);
      const score = words.every(w=>head.includes(w)||body.includes(w)) ?
        (head.includes(needle)?50:0)+words.reduce((n,w)=>n+(head.includes(w)?8:1),0) : 0;
      return {item,score};
    }).filter(x=>x.score).sort((a,b)=>b.score-a.score);
    status.textContent=chapters.length ? `找到 ${chapters.length} 个知识点` : '未找到匹配，请试试较短的词';
    const home = new URL(root.dataset.root,location.href);
    for (const {item} of chapters.slice(0,35)) {
      const li=doc.createElement('li'),a=doc.createElement('a'),info=doc.createElement('small');
      const target=new URL(item.url,home);
      a.href=target.href; a.textContent=item.title;
      a.addEventListener('click',()=>{
        setTimeout(()=>{
          if (target.pathname===location.pathname && target.hash) {
            const node=doc.getElementById(decodeURIComponent(target.hash.slice(1)));
            if (node) { let p=node.parentElement; while(p) { if(p.localName==='details') p.open=true; p=p.parentElement; } }
          }
        },0);
      });
      info.textContent=item.group; li.append(a,info); results.append(li);
    }
  });
  doc.addEventListener('keydown',event=>{
    if(event.key==='/' && !event.ctrlKey && !event.metaKey && !event.altKey && !event.target.matches('input, textarea,[contenteditable]') && !doc.querySelector('dialog[open]')){
      event.preventDefault(); doc.querySelector('[data-show="search"]').click();
    }
  });
  const progress=doc.getElementById('progress');
  if (!progress) return;
  const posKey='cs5494:progress:'+location.pathname;
  const resume=doc.getElementById('resume');
  const saved=Number(read(posKey));
  if(Number.isFinite(saved) && saved > 0 && !location.hash){
    resume.hidden=false;
    resume.addEventListener('click',()=>{ scrollTo({top:saved}); resume.hidden=true; });
  }
  function update(){
    const total=root.scrollHeight-innerHeight;
    const val=total>0?Math.max(0,Math.min(100,Math.round(scrollY/total*100))):100;
    progress.value=val; doc.getElementById('progress-label').textContent=val+'%';
  }
  addEventListener('scroll',()=>{update(); if(scrollY>0) save(posKey,String(scrollY));},{passive:true});
  addEventListener('resize',update);update();
})();
