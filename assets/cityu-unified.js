(() => {
  "use strict";
  const doc=document, root=doc.documentElement, body=doc.body;
  const kind=body.dataset.uCourse;
  if(!kind)return;
  const read=(key)=>{try{return localStorage.getItem(key)}catch{return null}};
  const save=(key,val)=>{try{localStorage.setItem(key,val)}catch{}};
  const media=matchMedia("(prefers-color-scheme: dark)");
  const key="cityu:"+kind+":theme";
  const own=doc.querySelector("#u-theme");
  const known=doc.querySelector("#study-theme,#theme");
  if(own){
    const apply=()=>{
      root.dataset.theme=read(key)||read("cs"+kind+":theme")||(media.matches?"dark":"light");
      own.setAttribute("aria-pressed",root.dataset.theme==="dark");
    };
    apply();media.addEventListener("change",apply);
    own.addEventListener("click",()=>{
      save(key,root.dataset.theme==="dark"?"light":"dark");apply();
    });
  }else if(known){
    const notify=()=>{let th=root.dataset.theme||root.dataset.studyTheme;if(th)save(key,th)};
    known.addEventListener("click",()=>queueMicrotask(notify));
  }
  const toc=doc.getElementById("toc");
  if(toc){
    const first=toc.querySelector("h3"), second=first?.nextElementSibling?.nextElementSibling;
    const lists=[first,second].filter(el=>el?.matches("h3")&&el.nextElementSibling?.matches("ol"));
    if(lists.length===2){
      const row=doc.createElement("div");row.className="u-tabs";
      const buttons=lists.map((el,i)=>{
        const b=doc.createElement("button");b.type="button";b.textContent=i===0?"本章目录":"课程目录";row.append(b);return b;
      });
      first.before(row);
      const select=(n)=>lists.forEach((el,i)=>{
        el.hidden=n!==i;el.nextElementSibling.hidden=n!==i;
        buttons[i].setAttribute("aria-pressed",n===i);
      });
      buttons.forEach((b,i)=>b.addEventListener("click",()=>select(i)));
      select(body.classList.contains("u-lesson")?0:1);
    }
  }
  let base=doc.querySelector(".u-brand")?.href;
  const last="cityu:"+kind+":last";
  if(base&&body.classList.contains("u-lesson")){
    const rel=new URL(location.href);
    const nested=new URL(".",base);
    if(rel.pathname.startsWith(nested.pathname)) {
      let url=rel.pathname.slice(nested.pathname.length);
      if(url&&!url.startsWith("/")&&!url.includes(".."))save(last,url);
    }
    const update=()=>{
      const max=Math.max(1,root.scrollHeight-root.clientHeight);
      root.style.setProperty("--u-progress",Math.min(100,100*root.scrollTop/max)+"%");
    };
    addEventListener("scroll",update,{passive:true});addEventListener("resize",update);update();
  }
  const resume=doc.getElementById("u-continue"), old=read(last);
  if(resume&&old&&/^(?:Lecture|chapters)\/[\w./-]+\.html$/.test(old)&&!old.includes("..")){
    resume.href=old;resume.hidden=false;
  }
  doc.addEventListener("keydown",event=>{
    if(event.key!=="Escape")return;
    const panel=doc.querySelector("dialog[open]");
    if(!panel)return;
    event.preventDefault();
    panel.close();
  },true);
})();
