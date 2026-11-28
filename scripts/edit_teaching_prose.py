"""Apply the authored prose edits, then separate public readings from provenance."""
from pathlib import Path
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit
import json, posixpath, re

_PROSE = json.loads(Path(__file__).with_name('lesson-prose.json').read_text())
VOID = {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
RELOCATE_AT = {
 '01/index.html': {'coverage'}, '02/index.html': {'source-coverage'}, '03/index.html': {'coverage'},
 '04/index.html': {'coverage'}, '05/chapters/04-variants.html': {'sources'},
 '06/chapters/05-tutorial.html': {'sources'}, '07/chapters/04-stable-diffusion.html': {'coverage'},
 '08-09/chapters/02-neural-3d.html': {'t3d-source-limits'},
 '08-09/chapters/05-tools.html': {'source-coverage'},
}
KEEP_AS_TEACHING = {
 '反向方差的这一步': '反向方差的缩放是初始化近似：假定传回的梯度分量近似不相关，并忽略梯度与本层权重的依赖。线性层的链式梯度等式仍精确成立。',
 '评级仅衡量本讲的学习依赖': '评级表示学习依赖：5/5 核心基础、4/5 重要方法、3/5 理解支撑、2/5 局部拓展、1/5 背景补充。评级不代表考试范围。',
 '词表较大可能把常见文本压缩': '较大词表可能把常见文本压成较少词元，但也会扩大嵌入和输出空间。取舍取决于语言与语料；不同检查点的词表大小可能不同。',
 '图示细节：第79页的 learning': '完成 BPE 合并后，词元 in 不会因为图中下一步没有持续高亮就拆回字符。',
}
EDITS = {
 '01/index.html': [
   ('课件列出四个共同特点：','生成任务常有四个特点：'),
   ('课堂用“生成一只猫”说明：','例如要生成一只猫，'),
   ('熊在黑板前讲课的例子进一步说明，训练资料不必存有完全相同的成图，模型可以重组学习到的对象与关系；这并不保证任意新组合都能成功生成。','同理，模型可以把学到的熊、黑板和动作组合成新画面；能表示一种组合，不等于能稳定生成任意组合。'),
 ],
 '02/index.html': [
   ('本讲先解决一个根本问题：为什么生成图像、文字等内容，要从 Probability distribution（概率分布）学起？关键在于，同一个要求通常对应许多合理结果。','同一个要求通常对应许多合理结果。Probability distribution（概率分布）描述各结果出现的可能性。'),
 ],
 '04/index.html': [
   ('课件第2页用Jev引出一个任务区分：有些应用需要一段逐词元生成的文字，有些只需要固定类型的决策结果，例如“是／否”或某个分类及概率。','先区分两种输出：逐词元生成的文字，和固定类型的决策结果，例如“是／否”或类别与概率。'),
   ('课件截图与发布方的时间、成本比较只属于其特定测试，不能推出任意任务都有相同加速，也不能从“输出类型受约束”推出所有判断都正确。失真的转录不足以确定其内部架构，本笔记不据此猜测实现。','Jev 的时间与成本数据来自特定测试。固定输出类型限制了结果格式，不保证结果正确，也不足以判定系统内部架构。'),
 ],
 '05/index.html': [
   ('课件第 3 页以 2014 年的 GAN 工作作背景。历史引入要服务于本课问题：前面的生成模型常显式计算概率，而 GAN 让我们只依赖抽出的样本学习。','2014 年的 GAN 工作展示了一种只用抽出的样本来学习的路线，区别于显式计算概率的模型。'),
 ],
 '05/chapters/02-gan.html': [
   ('课件用 α 表示阈值，这里不把它混同为统计检验中的显著性水平。','这里用 α 表示统计量的阈值，不是显著性水平。'),
 ],
 '05/chapters/04-variants.html': [
   ('课件第 38 页将上述曲线形容为 delta function，并不准确：θ=0 处为 0、其他地方为 log2 的函数，不是狄拉克 δ 分布。本教材保留准确的分段表达。原始 GAN 在最优 D 的分布目标中面临该困难；实际有限 D 与非饱和目标的梯度还受其他因素影响，不能把所有训练失败都归结成同一个零梯度原因。','这个函数只在 θ=0 时为 0，其他位置都是 log2，不是狄拉克 δ 分布。这个困难适用于最优 D 下的原始分布目标；有限 D 或非饱和训练的梯度还取决于模型与训练设置。'),
 ],
 '07/index.html': [
   ('先从容易抽样的 Gaussian distribution（高斯分布）取得随机数字，再让模型把它们转换成有结构的图像，是课件第 3 页的主线。','这里从易于抽样的 Gaussian distribution（高斯分布）取得随机数字，再把它们转换成有结构的图像。'),
 ],
 '08-09/chapters/02-neural-3d.html': [
   ('第41、56页用 Eulerian→Lagrangian 的语言组织路线：固定空间格子上存信号偏向Eulerian视角，直接跟踪几何采样点偏向Lagrangian视角。这里用于说明从体素转向点的研究思路；不是宣称两派互斥或后一派必然更强。','在固定的空间格上存信号是 Eulerian（欧拉）视角；跟踪几何采样点更接近 Lagrangian（拉格朗日）视角。它们对应观察空间的不同方式，体素与点不必互斥。'),
 ],
 '08-09/chapters/03-agents.html': [
   ('课件第85页并列三种机构表述，共同强调指令、规划与工具；并不是要背三句定义。本教材用“围绕目标，依据实际观察反复选择行动”作为操作性主线。课件第86页是排行榜静态截图：它能说明存在不同系统与评测，不足以证明某类模型永远取代另一类，也不作为当前排名。','不同定义都强调指令、规划或工具。判断一个系统是不是智能体，重点看它能否围绕目标，依据观察反复选择行动。比较不同系统时要区分所用评测和时间。'),
 ],
 '08-09/chapters/04-memory.html': [
   ('第105页特意将 Update Parameters（更新参数）画上叉，并标“Not Today”：本讲关注在权重不变时，凭新反馈改变下一次输入与决策。','这里保持模型权重不变，用反馈改变下一次输入与决策。'),
   ('第106页用“回忆一生全部经历”的图说明全部历史不断增长，长上下文也有空间、成本和相关性负担。HSAM/Hyperthymesia在这里是记忆现象的类比，本教材不将人的自传式记忆与模型内部机制等同。','全部历史会不断增长；把每条记录塞进上下文既占空间，也会夹进无关信息。HSAM/Hyperthymesia 提供的是类比，不是模型的内部机制。'),
 ],
 '08-09/chapters/05-tools.html': [
   ('第117页列出Search Engine（搜索引擎）、Python与其他AI。工具可以看作 Function（函数）：给定有明确含义的输入，执行某项操作，返回结果。','Search Engine（搜索引擎）、Python 和其他 AI 都可以当作工具。把工具看成 Function（函数）：给定输入，执行操作，返回结果。'),
   ('30°C是课件演示值，本教材没有查询真实历史天气，不把它当气象事实。','30 °C 是示例返回值，不是实测天气。'),
 ],
 '10/chapters/02-vision-language.html': [
   ('原论文先用图文对学视觉和语言的对接，再用视觉指令与答案样本把“看图续写”变成“按具体要求回答”。','LLaVA 先用图文对接通视觉和语言表示，再用视觉指令及答案训练，学会按问题作答。'),
 ],
}

class Node:
    def __init__(self,tag,attrs,start,open_end,parent=None):
        self.tag,self.attrs,self.start,self.open_end,self.parent=tag,dict(attrs),start,open_end,parent
        self.end=open_end
        self.children=[]
    def classes(self): return set(self.attrs.get('class','').split())

class Parse(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=False)
        self.source=source
        self.lines=[0]+[m.end() for m in re.finditer('\n',source)]
        self.root=Node('',[],0,0)
        self.root.end=len(source)
        self.stack=[self.root]
        self.nodes=[]
        self.feed(source)
        self.close()
    def pos(self):
        line,col=self.getpos()
        return self.lines[line-1]+col
    def start(self,tag,attrs,push):
        st=self.pos(); parent=self.stack[-1]
        n=Node(tag,attrs,st,st+len(self.get_starttag_text()),parent)
        parent.children.append(n); self.nodes.append(n)
        if push and tag not in VOID: self.stack.append(n)
    def handle_starttag(self,tag,attrs): self.start(tag,attrs,True)
    def handle_startendtag(self,tag,attrs): self.start(tag,attrs,False)
    def handle_endtag(self,tag):
        z=self.pos()
        for idx in range(len(self.stack)-1,0,-1):
            if self.stack[idx].tag==tag:
                self.stack[idx].end=self.source.index('>',z)+1
                self.stack=self.stack[:idx]
                return

def plain(s): return unescape(re.sub(r'<[^>]*>',' ',s))
def replace_ranges(s, changes):
    end=len(s)
    for a,z,new in reversed(sorted(changes)):
        assert 0<=a<=z<=end,(a,z,end)
        s=s[:a]+new+s[z:]
        end=a
    return s

def lesson_prose(path,body):
    key=path.removeprefix('Lecture/')
    lead,motive,cue=_PROSE[key]
    parsed=Parse(body)
    first=next(n for n in parsed.nodes if n.tag=='p')
    baseline=body[first.start:first.end]
    body=replace_ranges(body,[(first.open_end,first.end-len('</p>'),escape(lead))])
    head, sep, case=body.partition('<section class="case-review"')
    assert sep,path
    case,count=re.subn(r'</div>\s*<p>.*?</p>(?=\s*<div class="worked-example")',lambda _:'</div>\n<p>'+escape(motive)+'</p>',case,flags=re.S)
    assert count==1,path
    case,count=re.subn(r'(<p class="memory-cue"><strong>记忆线索：</strong>).*?(</p>)',lambda m:m[1]+escape(cue)+m[2],case,count=1,flags=re.S)
    assert count==1,path
    body=head+sep+case
    for old,new in EDITS.get(key,[]):
        body=body.replace(old,new)
    # Retain attribution-bearing scope displaced from the lead, not the old introductory wording.
    meta=[]
    if key=='08-09/index.html':
        meta.append('<p>CS5494-week8&amp;9.pdf：前两页教材对应原 PDF 第 1–83 页三维部分，后三页教材对应第 84–140 页智能体部分；并采用 transcript8.md 可用内容。</p>')
    if key=='05/chapters/03-tutorial.html':
        meta.append('<p>原资料为 PDF 导出的 Notebook；部分代码截断，且有文字与代码不一致处。教材使用教学修订版。</p>')
    if key=='07/chapters/04-stable-diffusion.html':
        meta.append('<p>教程据 Colab PDF；未重跑 GPU 推理。运行时间与图像是原记录，代码的历史 API 与依赖可能需要更新。</p>')
    # When the first paragraph includes a course citation rather than a teaching detail, preserve it here.
    if any(k in baseline for k in ('transcript8.md','Colab','PDF 导出')) and not meta:
        meta.append(baseline)
    return body,meta

def chapter_reference_id(path): return 'ref-'+path.lower().replace('/','-').removesuffix('.html')

def _link(path,ref,anchor=''):
    rel=posixpath.relpath('References/index.html',posixpath.dirname(path))
    return rel+'#'+ref+anchor

def _reference_html(fragment,path):
    # Archive-processing notes do not help a reader find a source or learn a concept.
    workflow_starts = (
        '重复架构页、目录页、致谢页已合并',
        'ZIP 的5个成员与根目录相应文件逐字节哈希一致',
        '来源：本次资料递归清单与逐页/逐行阅读记录',
        '正文保持可离线阅读；外部论文链接供核验',
    )
    fragment=re.sub(r'<p(?:\s[^>]*)?>.*?</p>',
                    lambda m: '' if plain(m[0]).strip().startswith(workflow_starts) else m[0],
                    fragment,flags=re.S)
    # Keep existing attribution links navigable after moving them out by one directory.
    def rebase(m):
        href=unescape(m[2]); parsed=urlsplit(href)
        if parsed.scheme or parsed.netloc: return m[0]
        target=posixpath.normpath(posixpath.join(posixpath.dirname(path),parsed.path)) if parsed.path else path
        value=urlunsplit(('', '', posixpath.relpath(target,'References'), parsed.query,parsed.fragment))
        return m[1]+escape(value,quote=True)+m[3]
    fragment=re.sub(r'(href=")([^"]*)(")',rebase,fragment)
    # Reference headings retain their old targets in the corresponding teaching page.
    fragment=re.sub(r'\s+id="[^"]+"','',fragment)
    fragment=re.sub(r'\s+aria-labelledby="[^"]+"','',fragment)
    fragment=re.sub(r'\.study-work/[\w./-]+','内部整理记录',fragment)
    return fragment

def extract(path,body,extra=()):
    parsed=Parse(body); key=path.removeprefix('Lecture/')
    heard=''; items=[]; coverage=[]; changes=[]; blocked=[]
    title_ids=RELOCATE_AT.get(key,set())
    for node in parsed.nodes:
        if node.tag not in {'h2','h3'} or node.attrs.get('id') not in title_ids: continue
        par=node.parent
        if par.tag=='section' and par.children[0] is node:
            a,z=par.start,par.end
        else:
            a=node.start
            others=[q.start for q in par.children if q.start>a and (q.tag=='h2' or 'case-review' in q.classes())]
            z=min(others,default=par.end if par is parsed.root else body.rfind('</'+par.tag+'>',par.open_end,par.end))
        nested=[n.attrs.get('id') for n in parsed.nodes if a<=n.start<z and n.attrs.get('id')]
        if a==par.start and par.attrs.get('id') and par.attrs['id'] not in nested: nested.append(par.attrs['id'])
        aliases=''.join(f'<span id="{escape(i,quote=True)}"></span>' for i in nested)
        href=_link(path,chapter_reference_id(path))
        changes.append((a,z,aliases+f'<p><a href="{href}">本章参考资料与阅读边界</a></p>'))
        blocked.append((a,z))
        coverage.append(_reference_html(body[a:z],path))
    for node in parsed.nodes:
        if any(a<=node.start<z for a,z in blocked): continue
        raw=body[node.start:node.end]
        tx=plain(raw).strip()
        if node.tag in {'h2','h3','h4'} and node.attrs.get('id'): heard=' '.join(tx.split())
        if node.tag!='p': continue
        classes=node.classes()
        certain=bool(re.match(r'^(资料[：:]|教材采用课件 PDF|本教材覆盖 Lecture 5|教材覆盖本地资料|评级表示对理解本资料的作用.+转录没有逐段时间戳)',tx))
        if 'source' not in classes and not certain: continue
        keep=next((v for k,v in KEEP_AS_TEACHING.items() if tx.startswith(k)),None)
        if key=='02/index.html' and '原图均值明确为' in tx:
            mean=re.search(r'<math\b.*?</math>',raw,re.S)
            assert mean
            changes.append((node.start,node.end,'<p>图中两个坐标的均值分别是 0.3 与 3.3，写为 '+mean[0]+'。下面的四点例子另外给出一组可手算的数据。</p>'))
        elif keep:
            changes.append((node.start,node.end,'<p>'+escape(keep)+'</p>'))
        else:
            changes.append((node.start,node.end,''))
        # Repeated omission/write-process notices do not belong in the published references.
        if not tx or re.match(r'^(本地图示未转载|课程 Notebook 原代码未转载|解释性前置补充，仅展开本块)',tx): continue
        reference=_reference_html(raw,path)
        if reference and (not items or items[-1]!=(heard,reference)):
            items.append((heard,reference))
    body=replace_ranges(body,changes)
    body=body.replace('Review and Source Coverage（复盘与资料覆盖）','Review（复盘）')
    slug=chapter_reference_id(path)
    grouped={}
    for label,html in items:
        if html not in grouped.setdefault(label,[]): grouped[label].append(html)
    notes=''.join(f'<li>{("<strong>"+escape(label)+"</strong>") if label else ""}{"".join(lines)}</li>' for label,lines in grouped.items())
    if notes:
        notes='<details><summary>查看本章逐项来源</summary><ul>'+notes+'</ul></details>'
    return body, '<section><h2 id="'+slug+'"><a href="../'+escape(path,quote=True)+'">{title}</a></h2>'+''.join(extra)+notes+''.join(coverage)+'</section>',sum(map(len,grouped.values()))

# Page-number references are metadata; retain the adjoining observation, qualifier or correction.
_LOCATOR = re.compile(
    r'(?:分?别?参见\s*|见\s*|按\s*|据\s*|在\s*|从\s*)?'
    r'(?:课件|讲义|原资料|原图|原 PDF|教程 PDF|Tutorial PDF|PDF|资料|投影片|L1|L2|L3|L4|L5|L6|L7)?\s*'
    r'第\s*\d+(?:\s*(?:[–—−~～-]|、|和|至|及|与)\s*\d+)*\s*页',
    re.I,
)
_ATTR_LABEL = re.compile(r'^(?:必要核验|外部核验|外部查证|外部核实|外部补充与核验|外部核验与补充|源文件位置|供核对|参考阅读)\s*[：:]')
_NOISE_PREFIX = re.compile(r'^(?:有据校正|资料校正|核对说明|来源识别)[。：:\s]+')
_SECONDARY = {
 '03/index.html': [
    ('转录还比较了 Full independence','另一条路线是 Full independence'),
    ('全部9行已审阅','对照涉及9行'),
 ],
 '05/chapters/03-tutorial.html': [
    ('另一种一致方案是 G 用 sigmoid 输出 [0,1]，但本教材保留源代码 Tanh 以方便对照。','也可以用 sigmoid，让真实图和生成图统一在 [0,1]；这里用 Tanh，统一在 [−1,1]。'),
    ('原文写 Max pooling，但实际代码是平均池化，本教材以代码为准','此处代码使用平均池化，不是 Max pooling（最大池化）'),
    ('本教材也没有生成新的训练结果。',''),
 ],
 '05/chapters/04-variants.html': [
    ('本教材只展开课件的双向对抗和循环一致性，不把未提供的网络细节或额外正则项当作本课要求。',''),
 ],
 '06/chapters/05-tutorial.html': [
    ('本教材采用公式与代码一致的符号。','以公式与代码中的负号为准。'),
 ],
 '07/index.html': [
    ('转录开头 T011–T020 提到数学密集部分可能不纳入期末的课堂安排；这只是该次课堂口头信息，具体考核仍需查课程正式通知。本书仍完整解释课件推导。','考核范围以当期正式课程通知为准。'),
 ],
 '07/chapters/02-forward.html': [
    ('这就是课件“Adding Gaussian noise ⇔ sampling”的含义：固定输入再加随机数，等价于从一个平移后的分布抽样，不是每一次都恰好抽到均值。','所以，给固定输入加高斯噪声，等价于从平移后的高斯分布抽样。均值是抽样的中心，不是每次抽到的值。'),
    ('不能模拟课件中的逐像素噪声。','不能产生每个像素独立变化的噪声。'),
    ('二者要分开，不能把课件示意参数写成原论文配置。','前一组参数用于说明线性增加，后一组是实验配置。'),
 ],
 '08-09/chapters/02-neural-3d.html': [
    ('转录中“average pooling”不能作为该论文实现的结论','这里求最大值，不是平均值'),
 ],
 '08-09/chapters/03-agents.html': [
    ('的视频是课堂演示截图，本教材没有观看完整视频，不据截图推断比赛胜负或模型普遍水平。','的截图只能说明当时演示的状态，不能判断比赛结果或模型水准。'),
    ('本教材不把它替换成另一个项目，也不复原未观看视频中的行为。',''),
 ],
}
def polish_locator_prose(path,body):
    key=path.removeprefix('Lecture/')
    parser=Parse(body); changes=[]; refs=[]
    for node in parser.nodes:
        if node.tag not in {'p','figcaption'} or 'source' in node.classes(): continue
        if any(a in node.classes() for a in ('importance','rating')): continue
        # Handle direct prose and captions, not equations, code, source tables, or interactive content.
        raw=body[node.open_end:node.end-len('</'+node.tag+'>')]
        if not raw or '<pre' in raw or not node.end>node.open_end: continue
        direct=plain(raw).strip()
        if _ATTR_LABEL.match(direct):
            refs.append(_reference_html('<p>'+raw+'</p>',path))
            changes.append((node.start,node.end,''))
            continue
        edited=raw
        for old,new in _SECONDARY.get(key,[]):
            edited=edited.replace(old,new)
        if any(q in edited for q in ('课件','PDF','第','讲义')):
            # Check requirements and actual page counts belong in instructions. Only lecture attribution
            # is rewritten. Locator-bearing passages are copied to the corresponding reference group.
            pattern=r'(^|[。！？；]\s*)(?P<loc>'+_LOCATOR.pattern+r')(?P<next>图文|图中|右图|左图|原图|的|记录|例示|将|指出|用|以|把|给|画|还|则|是|列|展示|说明|显示|比较|写|提出|标题|介绍|后一行|底部|假设|包含|按|分别|台词|将|下方|示例|为)'
            def direct_lead(m):
                next_=m['next']
                if m['loc'].strip().startswith(('按','据','从','参见','见')):
                    return m.group(0)
                if next_=='的': return m[1]+'这里的'
                if next_ in {'图文','图中','右图','左图','原图','标题','后一行','底部','台词','示例'}:
                    return m[1]+next_
                if next_=='假设': return m[1]+'假设'
                if next_=='记录': return m[1]+'一次记录显示'
                return m[1]+'这里'+next_
            edited=re.sub(pattern,direct_lead,edited,flags=re.I)
        edited=_NOISE_PREFIX.sub('',edited)
        # Remaining page locators may sit mid-sentence. Replace only the reference,
        # not the adjoining object, experimental value, formula or applicability limit.
        def local_phrase(m):
            loc=m[0].strip()
            tail=edited[m.end():].lstrip()
            if tail.startswith(('图中','右图','左图','原图','的','中的','底部','右侧','左侧','表中','表格','表的','截图','原版')):
                return '图' if tail.startswith(('底部','右侧','左侧','中的')) else '示例' if tail.startswith('的') else ''
            if loc.startswith(('参见','分别参见','见')): return '见参考资料'
            if loc.startswith(('按','据','从')): return loc[0]+'图中'
            if loc.startswith('在'): return '在示例中'
            if tail.startswith(('；','。','，','、','）',')','］','↗')): return '相关示例'
            return '示例中'
        if _LOCATOR.search(edited):
            edited=_LOCATOR.sub(local_phrase,edited)
        if edited==raw: continue
        if _LOCATOR.search(direct) or any(k in direct for k in ('转录','原资料','原文')):
            refs.append(_reference_html('<p>'+raw+'</p>',path))
        changes.append((node.open_end,node.end-len('</'+node.tag+'>'),edited))
    return replace_ranges(body,changes),refs
