"""Build the static CS5494 handbook from private local textbook exports."""
import argparse, html, json, re, posixpath
from unify_ui import transform
from edit_teaching_prose import lesson_prose, extract, polish_locator_prose
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit
ROOT=Path(__file__).resolve().parents[1]
CANVAS='https://canvas.cityu.edu.hk/courses/70599'
REPO='https://github.com/yqia03/Topics-in-Generative-AI-learning-notes-and-files-CityUHK-cs5494'
WEEKS=[
 ('01','Lecture1','Perception and Generation（感知与生成）','从任务需要的输出出发，区分判别、生成和神经网络表示。'),
 ('02','Lecture2','Probability Distributions（概率分布基础）','从离散与连续变量到 Gaussian、分解和条件概率。'),
 ('03','Lecture3','Autoregressive Models（自回归模型）','从联合概率的链式分解走到逐步采样。'),
 ('04','Lecture4','Large Language Model Foundations（大语言模型基础）','词元、注意力、解码与 KV cache。'),
 ('05','Lecture5','Generative Adversarial Networks（生成对抗网络）','看清 GAN 损失、梯度流与训练变体。'),
 ('06','Lecture6','Variational Autoencoders（变分自编码器）','从潜变量、重建和先验走到 ELBO。'),
 ('07','Lecture7','Diffusion Models（扩散模型）','从加噪、去噪训练到潜空间扩散。'),
 ('08-09','Lecture8&9','3D Vision and AI Agents（三维视觉与智能体）','比较三维表示、渲染及智能体的记忆、工具与控制循环。'),
 ('10','Lecture10','Large Foundation Models: VLM & VLA（大型基础模型）','从图文对比匹配到视觉问答、分割与机器人动作。'),
]
BODY=re.compile(r'<article class="textbook-body">(.*)</article>\s*(?:(?:<nav class="page-links"[^>]*>.*?</nav>)\s*)?<footer class="book-footer"[^>]*>.*?</footer>\s*</main>',re.S)
TITLE=re.compile(r'<h1[^>]*id="page-title"[^>]*>(.*?)</h1>',re.S)
HEADING=re.compile(r'<h([23])\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</h\1>',re.S)
LINK=re.compile(r'<a\b([^>]*?)\bhref\s*=\s*("[^"]*"|\x27[^\x27]*\x27)([^>]*)>(.*?)</a>',re.S|re.I)
SAFE_HOSTS={
'canvas.cityu.edu.hk','papers.baulab.info','proceedings.mlr.press','openaccess.thecvf.com',
'typesafe.ai','cdn.openai.com','www.unicode.org','huggingface.co','github.com','docs.mistral.ai',
'arxiv.org','docs.nvidia.com','docs.pytorch.org','proceedings.neurips.cc','www.nature.com',
'yann.lecun.org','pytorch.org','papers.neurips.cc','www.physicalintelligence.company',
'wang-ps.github.io','stanford.edu','www.matthewtancik.com','repo-sam.inria.fr','dreamfusion3d.github.io',
'eckertzhang.github.io','research.google','arxiv.org','aclanthology.org','openai.com'
}
def esc(s): return html.escape(s,quote=True)
def plain(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]*>',' ',s))).strip()
def relative(path, target):
    return posixpath.relpath(target, posixpath.dirname(path) or '.')
def wrap(path,title,content,anchors=(),lesson=False):
    rel=lambda p:relative(path,p)
    nav=[('index.html','课 程'),('Assignment/index.html','作 业'),('Project/index.html','项 目'),('Tutorials/index.html','实 操')]
    chapter=''.join(f'<li><a href="#{esc(key)}">{esc(label)}</a></li>' for key,label in anchors)
    lessons=''.join(f'<li><a href="{rel(f"Lecture/{num}/index.html")}">{num} · {esc(label)}</a></li>' for num,_,label,_ in WEEKS)
    fallback=f'<noscript><details><summary>课程导航</summary><ol>{lessons}</ol></details></noscript>'
    return f"""<!doctype html>
<html lang="zh-CN" data-root="{rel('index.html')}" data-lesson="{int(lesson)}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="CityUHK CS5494 生成式 AI 入门学习教材">
<meta name="color-scheme" content="light dark"><title>{esc(title)} · CS5494</title>
<link rel="stylesheet" href="{rel('assets/textbook.css')}"><link rel="stylesheet" href="{rel('assets/site.css')}">
<script src="{rel('assets/search.js')}" defer></script><script src="{rel('assets/app.js')}" defer></script>
</head><body><a class="skip-link" href="#main">跳到正文</a>
<header class="sitebar"><a class="brand" href="{rel('index.html')}">CS<span>5494</span></a>
<nav aria-label="站点入口">{''.join(f'<a href="{rel(p)}">{s}</a>' for p,s in nav)}</nav>
<div class="controls"><button type="button" data-show="toc">目录</button><button type="button" data-show="search">搜索</button><button type="button" id="theme" aria-label="切换深浅主题">主题</button></div>
</header>
<dialog id="toc" aria-labelledby="toc-heading"><div class="dialog-top"><h2 id="toc-heading">阅读目录</h2><button data-close type="button">关闭</button></div>
{'<h3>本页</h3><ol>'+chapter+'</ol>' if chapter else ''}<h3>课程</h3><ol>{lessons}</ol></dialog>
<dialog id="search" aria-labelledby="search-heading"><div class="dialog-top"><h2 id="search-heading">全文搜索</h2><button data-close type="button">关闭</button></div>
<label for="query">搜索概念、英文术语或缩写</label><input id="query" type="search" autocomplete="off" placeholder="例如：KV cache、ELBO、对比学习">
<p id="search-status" role="status">输入后开始搜索</p><ol id="results"></ol></dialog>
{fallback}
<main id="main" class="reading{' lesson-content' if lesson else ''}"><p class="badge">CITYUHK · TOPICS IN GENERATIVE AI</p><h1 id="page-title">{esc(title)}</h1>
{'<aside class="progress"><progress id="progress" value="0" max="100" aria-label="阅读进度"></progress><span id="progress-label">0%</span><button id="resume" hidden>继续上次位置</button></aside>' if lesson else ''}
{content}
</main><footer><a href="{rel('index.html')}">课程首页</a> · <a href="{CANVAS}">CityUHK Canvas</a> · <a href="{REPO}">GitHub</a></footer>
</body></html>"""
def clean(body, source_path, mapping, path,audit):
    if 'Lecture1' in source_path.parts:
        body, count = re.subn(
            r'<article>\s*<h3 id="guide-5">.*?</article>',
            f'<article><h3 id="guide-5">Logistics and Communication（课程安排与沟通）</h3><p>上课、辅导、联系方式和特殊安排请以 <a href="{CANVAS}">Canvas 课程公告</a>为准。</p></article>',
            body, count=1, flags=re.S)
        if count != 1:
            raise ValueError('Check Lecture 1 staff/contact section before publication')
    # Never copy Canvas attachments, asset binaries or verbatim transcript navigation.
    def figure(match):
        if not re.search(r'<(?:img|audio|video|iframe)\b',match[0],re.I):
            return match[0]
        audit['figures_omitted']+=1
        return '<p class="source">本地图示未转载。请结合上下文或在 Canvas 查阅原课件。</p>'
    body=re.sub(r'<figure\b[^>]*>.*?</figure>',figure,body,flags=re.S|re.I)
    body=re.sub(r'<(?:img|source)\b[^>]*>',r'',body,flags=re.I)
    body=re.sub(r'data-original=(?:"[^"]*"|\x27[^\x27]*\x27)', '', body)
    # Remove identifiable/pasted excerpts; keep authored conceptual explanations and code examples.
    def code(match):
        txt=plain(match[0])
        if 'Lecture6' in source_path.parts and source_path.name=='05-tutorial.html' or re.search('原教程|原资料|据图转录|课件第.{0,10}两行操作|def image_grid',txt):
            audit['copied_code_omitted']+=1
            return '<p class="source">课程 Notebook 原代码未转载。可沿本段步骤练习，并到 Canvas 打开课程示例。</p>'
        return match[0]
    body=re.sub(r'<pre\b[^>]*>.*?</pre>',code,body,flags=re.S|re.I)
    def href(match):
        value=html.unescape(match[2][1:-1]); label=match[4]; url=urlsplit(value)
        if url.scheme=='https' and url.hostname in SAFE_HOSTS and not url.query and not any(s in url.path for s in ('/pull/','/issues/','/drive/')):
            return f'<a href="{esc(value)}" rel="noopener noreferrer">{label}</a>'
        if not url.scheme and not url.hostname and (not url.path or not url.path.startswith('/')):
            dest=(source_path.parent / unquote(url.path)).resolve() if url.path else source_path.resolve()
            if dest in mapping:
                target=('' if dest==source_path.resolve() else relative(path,mapping[dest]))+('#'+esc(unquote(url.fragment)) if url.fragment else '')
                if target: return f'<a href="{target}">{label}</a>'
        audit['source_links_replaced']+=1
        if re.search('课件|源文档|原文|教材原|PDF|原资料|原始源码',plain(label),re.I):
            return f'<a href="{CANVAS}/files" class="source-jump">{label}（Canvas）</a>'
        if re.search('下载|转录|录音|Notebook|Colab',plain(label),re.I):
            return f'<span class="source">{label}（本地或 Canvas）</span>'
        return label
    body=LINK.sub(href,body)
    return body
def write(path,text):
    output=ROOT/path;output.parent.mkdir(parents=True,exist_ok=True);output.write_text(text,encoding='utf-8')
def build(course):
    references=[]; index=[];audit={'figures_omitted':0,'copied_code_omitted':0,'source_links_replaced':0,'retained_pages':0,'fingerprints_match':0,'fingerprints_total':0,'source_fingerprints_match':0,'source_fingerprints_total':0}
    mapping={};groups=[]
    for number,name,label,desc in WEEKS:
        textbook=course/name/'textbook'
        catalog=json.loads((textbook/'textbook-index.json').read_text())
        compiled=[]
        for source in catalog.get('sources',[]):
            audit['source_fingerprints_total']+=1
            actual=(textbook.parent/source['path']).resolve()
            if actual.is_relative_to(course) and actual.is_file() and sha256(actual.read_bytes()).hexdigest()==source.get('sha256'):
                audit['source_fingerprints_match']+=1
        for page in catalog['pages']:
            f=(textbook/page['path']).resolve()
            if not f.is_relative_to(textbook.resolve()):
                raise ValueError(f'Unsafe chapter path {f.name}')
            content=f.read_text()
            audit['fingerprints_total']+=1
            if sha256(f.read_bytes()).hexdigest()==page['sha256']: audit['fingerprints_match']+=1
            body=BODY.search(content); title=TITLE.search(content)
            if not body or not title:
                raise ValueError(f'Could not extract textbook body from {f.name}')
            path=f'Lecture/{number}/{page["path"]}'
            mapping[f]=path
            compiled.append((path,f,plain(title[1]),body[1]))
        groups.append((number,label,desc,compiled))
    for number,label,desc,compiled in groups:
        series=''.join(f'<li><a href="{{}}">{esc(title)}</a></li>' for _,_,title,_ in compiled)
        for position,(path,f,title,body) in enumerate(compiled):
            body=clean(body,f,mapping,path,audit)
            body, displaced = lesson_prose(path,body)
            body, reference, count = extract(path,body,displaced)
            body, explanatory_sources = polish_locator_prose(path,body)
            if explanatory_sources:
                reference=reference.removesuffix('</section>')+'<details><summary>课件对应的例证与说明</summary>'+''.join(explanatory_sources)+'</details></section>'
            references.append(reference.replace('{title}',esc(title)))
            audit['relocated_attributions']=audit.get('relocated_attributions',0)+count
            anchors=[]
            for h in HEADING.finditer(body):
                key=h[2];term=plain(h[3]);anchors.append((key,term))
            for (h,next_h) in zip(list(HEADING.finditer(body)),list(HEADING.finditer(body))[1:]+[None]):
                aliases=re.search(r'data-aliases="([^"]*)"',h[0])
                index.append({'title':plain(h[3]),'url':path+'#'+h[2],'group':f'Lecture {number}',
                              'aliases':html.unescape(aliases[1]).replace('|',' ') if aliases else '',
                              'text':plain(body[h.end():next_h.start() if next_h else len(body)])})
            cards=series.format(*(relative(path,p) for p,*_ in compiled))
            nav=f'<details class="chapters"><summary>Lecture {number} · 本讲章节</summary><ol>{cards}</ol></details>' if len(compiled)>1 else ''
            neighbors=[]
            for off,label2 in ((-1,'上一章'),(1,'下一章')):
                at=position+off
                if 0<=at<len(compiled):
                    p,_,t,_=compiled[at]
                    neighbors.append(f'<a href="{relative(path,p)}">{label2}：{esc(t)}</a>')
            foot=f'<nav class="sequence" aria-label="相邻章节">{"".join(neighbors)}</nav>'
            intro=f'<p class="intro">{esc(desc)}</p>'
            write(path,wrap(path,title,intro+nav+'<article class="textbook-body">'+body+'</article>'+foot,anchors,True))
            audit['retained_pages']+=1
    cards=''.join(f'<li><a href="Lecture/{num}/index.html"><span>LECTURE {num}</span><strong>{esc(title)}</strong><small>{esc(desc)}</small></a></li>' for num,_,title,desc in WEEKS)
    home=f'''<p class="intro">先学概率分布如何描述多种合理结果，再学自回归、GAN、VAE、扩散和多模态模型怎样生成样本。每讲有完整算例和自查问题。</p>
<div class="home-links"><a href="Assignment/index.html">Assignment · 作业</a><a href="Project/index.html">Project · 项目</a><a href="Tutorials/index.html">Tutorials · 实操</a></div>
<h2 id="resources">课程资源与复习</h2>
<ul><li><a href="Tutorials/index.html#exam-review">样卷复习</a> · 按题型回到相关讲次，练习怎样把条件概率合成一个结果。</li>
<li><a href="Project/index.html#paper-presentation">第 11–13 周小组论文展示</a> · 查看讲解时长和问答安排，练习怎样用论文里的结果支持一句结论。</li>
<li><a href="Project/index.html#qlora-presentation">课程作品：QLoRA 论文讲解</a> · 看原演讲，再用两个小算例理解低秩适配和 4-bit 量化。</li></ul>
<h2 id="course-materials">课件下载</h2>
<p>下载各讲课件。<a href="Assignment/index.html#assignment-1">作业题面</a>、<a href="Project/index.html#paper-presentation">项目说明</a>和<a href="Tutorials/index.html">实操资料</a>在对应目录。</p>
<ul><li><a href="Lecture/materials/course-introduction.pdf">课程导读（联系方式页未公开）（PDF）</a></li><li><a href="Lecture/materials/lecture-01.pdf">第 1 讲 · Perception and Generation（PDF）</a></li><li><a href="Lecture/materials/lecture-02.pdf">第 2 讲 · Probability Distributions（PDF）</a></li><li><a href="Lecture/materials/lecture-03.pdf">第 3 讲 · Autoregressive Models（PDF）</a></li><li><a href="Lecture/materials/lecture-04.pdf">第 4 讲 · Large Language Model Foundations（PDF）</a></li><li><a href="Lecture/materials/lecture-05.pdf">第 5 讲 · Generative Adversarial Networks（PDF）</a></li><li><a href="Lecture/materials/lecture-06.pdf">第 6 讲 · Variational Autoencoders（PDF）</a></li><li><a href="Lecture/materials/lecture-07.pdf">第 7 讲 · Diffusion Models（移除访问权限不明的链接页）（PDF）</a></li><li><a href="Lecture/materials/lecture-08-09.pdf">第 8–9 讲 · 3D Vision and AI Agents（PDF）</a></li><li><a href="Lecture/materials/lecture-10.pdf">第 10 讲 · VLM &amp; VLA（PDF）</a></li></ul>
<h2 id="lectures">按讲阅读</h2><p>第 8、9 讲合读；第 11–13 周是小组论文展示。</p>
<ul class="lecture-cards">{cards}</ul>
<h2 id="references">References（参考资料）</h2><p><a href="References/index.html">按讲查找原始课件、论文和资料说明</a>。</p>'''
    write('index.html',wrap('index.html','生成式人工智能学习手册',home,[('resources','课程资源与复习'),('course-materials','课件下载'),('lectures','按讲阅读'),('references','参考资料')]))
    for section in ['Assignment','Project','Tutorials']:
        config=json.loads((ROOT/section/'page.json').read_text())
        path = f'{section}/index.html'
        body = config['body']
        anchors = []
        index.append(dict(title=config['title'],url=path,group='课程资源',text=plain(body)))
        for guide in config.get('sections', []):
            anchor, title = guide['id'], guide['title']
            paragraphs = '\n'.join(guide['html'])
            anchors.append((anchor, title))
            body += f'\n<h2 id="{esc(anchor)}">{esc(title)}</h2>\n{paragraphs}'
            index.append(dict(title=title, url=f'{path}#{anchor}', group='课程资源',
                              aliases=guide.get('aliases', ''), text=plain(paragraphs)))
        body, reference, count = extract(path,body)
        if count: references.append(reference.replace('{title}',esc(config['title'])))
        write(path, wrap(path, config['title'], body, anchors))
    reference_intro=f'''<p class="intro">按章节查课件页码、阅读来源和必要的资料说明。</p>
    <p><a href="../index.html#course-materials">下载获准分享的课件</a> · <a href="{CANVAS}/files">Canvas 原资料</a>（需学校账号）。课件版权由原权利人保留；共享副本去除了部分个人联系方式与访问链接。</p>'''
    # Each chapter starts as a heading with its own stable collection of links and citation notes.
    refs=''.join(references)
    ref_anchors=[(h[2],plain(h[3])) for h in HEADING.finditer(refs)]
    write('References/index.html',wrap('References/index.html','References（参考资料）',reference_intro+refs,ref_anchors))
    index.append(dict(title='References（参考资料）',url='References/index.html',group='课程资源',text='课件 论文 参考来源 阅读范围'))
    (ROOT/'assets/search.js').write_text('window.CS5494_SEARCH = '+json.dumps(index,ensure_ascii=False)+';\n')
    print(json.dumps(audit,ensure_ascii=False,indent=2))
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course',required=True,type=Path)
    args=parser.parse_args()
    build(args.course.resolve())
    transform(ROOT, "5494", ROOT / "assets")
