"""Apply the shared CS5486-style shell to current generated handbook HTML."""
from pathlib import Path
from html.parser import HTMLParser
from html import escape, unescape
import argparse, os, re
from urllib.parse import urlsplit

COURSES={
 '5494': ('生成式人工智能','Topics in Generative AI','从概率、模型与训练出发，理解生成模型为何这样设计。'),
 '5495': ('可解释人工智能','Explainable AI','从能手算的例子出发，理解模型解释的含义、用法和边界。'),
 '6480': ('多智能体 AI 与计算经济学','Multi-agent AI and Computational Economics','从分配、博弈和市场的小例子出发，理解多智能体机制。'),
}
MARK='<!-- cityu-unified-v1 -->'
class Read(HTMLParser):
 def __init__(self):
  super().__init__();self.title=False;self.t=[];self.titles=[]
 def handle_starttag(self, tag, attrs):
  if tag=='h1':self.title=True
 def handle_endtag(self,tag):
  if tag=='h1' and self.title:
   self.titles.append(' '.join(''.join(self.t).split()));self.title=False;self.t=[]
 def handle_data(self,d):
  if self.title:self.t.append(d)
def rel(target, here):
 return os.path.relpath(target, here.parent).replace(os.sep,'/')

def transform(root,code,asset_dir):
 cname,ename,desc=COURSES[code]
 home=root/'index.html'
 if code=='5495': lessons=sorted(root.glob('chapters/[0-9][0-9].html'))
 else: lessons=sorted(root.glob('Lecture/[0-9]*/index.html'))
 pages=sorted({home,*lessons,*root.glob('Lecture/[0-9]*/chapters/*.html'),*[root/f'{n}/index.html' for n in ('Lecture','Project','Tutorials','Assignment','References')]})
 pages=[p for p in pages if p.exists()]
 labels={}
 for p in lessons:
  rr=Read();rr.feed(p.read_text()); title=rr.titles[0] if rr.titles else p.stem
  title=re.sub(r'^(?:Lecture|Chapter|第)\s*\d+(?:[–-]\d+)?\s*(?:讲|章)?\s*[·.｜|:：]?\s*','',title,flags=re.I)
  labels[p]=title
 for p in pages:
  s=p.read_text()
  if MARK in s:continue
  mode='home' if p==home else 'lesson' if p in lessons or 'chapters' in p.parts else 'doc'
  if p.parent.name=='Lecture': mode='doc'
  asset=rel(asset_dir/'cityu-unified.css',p)
  script=rel(asset_dir/'cityu-unified.js',p)
  markup=f'{MARK}<link rel="stylesheet" href="{asset}"><script defer src="{script}"></script>'
  if not re.search(r'<body\b[^>]*>',s):
   if '<main' not in s:raise ValueError(p)
   s=s.replace('<main','<body><main',1).replace('</html>','</body></html>',1)
  if '</head>' in s:s=s.replace('</head>',markup+'</head>',1)
  else:
   s=re.sub(r'<html\b[^>]*>',lambda m:m.group()+'<head>',s,count=1)
   s=re.sub(r'<body\b',lambda m:markup+'</head>'+m.group(),s,count=1)
  def body_attr(m):
   raw=m.group()[:-1]
   if re.search(r'\sclass="',raw): raw=re.sub(r'class="',f'class="u-{mode} ',raw,count=1)
   else: raw+=f' class="u-{mode}"'
   return raw+f' data-u-course="{code}">'
  s=re.sub(r'<body\b[^>]*>',body_attr,s,count=1)
  hlink=rel(home,p)
  theme_id='study-theme' if 'id="study-theme"' in s else 'theme' if 'id="theme"' in s else ''
  title=f'<span class="u-mark" aria-hidden="true">CS</span><strong>CS{code}</strong><span class="u-brand-label">{escape(cname)}</span>'
  brand=f'<a class="u-brand" href="{hlink}" aria-label="CS{code} 课程首页">{title}</a>'
  prog='<span class="u-progress" aria-hidden="true"><i></i></span>' if mode=='lesson' else ''
  theme='' if theme_id else '<button id="u-theme" type="button" aria-label="切换深浅主题" aria-pressed="false">主题</button>'
  if 'class="sitebar"' in s:
   s,n=re.subn(r'<a class="brand"[^>]*>.*?</a>',brand,s,count=1,flags=re.S)
   assert n==1,p
   s=s.replace('</header>',prog+'</header>',1)
  elif 'class="book-bar"' in s:
   s,n=re.subn(r'<a class="book-brand"[^>]*>.*?</a>',brand,s,count=1,flags=re.S)
   assert n==1,p
   s=s.replace('<div class="book-actions">','<div class="book-actions">'+f'<a class="u-home-link" href="{rel(root/"Assignment/index.html",p)}">作业</a>',1)
   i=s.index('</header>'); c=s.rfind('</div>',0,i)
   s=s[:c]+theme+s[c:i]+prog+s[i:]
  else:
   new=f'<header class="u-header">{brand}<nav class="u-actions" aria-label="课程入口"><a class="u-home-link" href="{hlink}">课程首页</a>{theme}</nav></header>'
   s=re.sub(r'<body\b[^>]*>',lambda m:m.group()+new,s,count=1)
  if mode=='home':
   n0=re.search(r'<h1\b[^>]*>.*?</h1>',s,re.S)
   assert n0,p
   old_title=n0.group()
   front=f'<section class="u-hero"><p class="u-kicker">CS{code} · {escape(ename.upper())}</p>{old_title}<p>{escape(desc)}</p><div class="u-flow">'
   if lessons:front+=f'<a class="u-chip u-primary" href="{rel(lessons[0],p)}">从第一讲开始</a>'
   for name,label in [('Assignment','作业'),('Project','项目'),('Tutorials','实践')]:
    if (root/name/'index.html').exists():front+=f'<a class="u-chip" href="{name}/index.html">{label}</a>'
   front+='<a id="u-continue" class="u-chip" href="#u-curriculum" hidden>继续上次阅读</a></div></section>'
   s=s[:n0.start()]+front+s[n0.end():]
   cards=''
   for j,l in enumerate(lessons,1):
    num=l.parent.name if code!='5495' else l.stem
    label=('补充 '+num if code=='6480' and j>=11 else 'LECTURE '+num)
    cards+=f'<li><a class="u-card" href="{rel(l,p)}"><small>{label}</small><strong>{escape(labels[l])}</strong></a></li>'
   if cards:
    section='<section id="u-curriculum" class="u-curriculum"><h2>课程目录</h2><ol class="u-grid">'+cards+'</ol></section>'
    if 'class="lecture-cards"' in s:
     # Use the unified cards as the chapter directory; retain nearby source/coverage notes.
     s=re.sub(r'<ul class="lecture-cards">.*?</ul>',lambda _:section,s,count=1,flags=re.S)
    else:
     start=re.search(r'<article\b[^>]*class="textbook-body"[^>]*>',s)
     if start:s=s[:start.start()]+section+s[start.start():]
     else:s=s.replace('</section>', '</section>'+section,1)
  if mode=='doc':
   m=re.search(r'<main(?:\s[^>]*)?>',s)
   if m:s=s[:m.end()]+f'<p class="u-breadcrumb"><a href="{hlink}">课程首页</a> / <span>课程资料</span></p>'+s[m.end():]
  p.write_text(s)
 print(f'CS{code}: unified {len(pages)} entry pages and {len(lessons)} chapter cards')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('code',choices=COURSES);args=p.parse_args()
 transform(args.root.resolve(),args.code,args.root.resolve()/'assets')
