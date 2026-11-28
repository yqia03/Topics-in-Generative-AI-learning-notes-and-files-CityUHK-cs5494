"""Check static, relative-path handbook links and public-release safety."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote,urlsplit
import json
import re
import sys
class Parsed(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids=Counter(); self.references=[]; self.h1=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs: self.ids[attrs['id']]+=1
        if tag=='h1': self.h1+=1
        for k in ('href','src'):
            if k in attrs: self.references.append((tag,k,attrs[k]))
    handle_startendtag=handle_starttag
def read_tree(root):
    data={}
    for p in sorted(root.rglob('*.html')):
        doc=Parsed()
        doc.feed(p.read_text(encoding='utf-8'))
        data[p.resolve()]=doc
    return data
def main(root):
    data=read_tree(root);errors=[]
    def test(source,v):
        parts=urlsplit(v)
        if parts.scheme=='https' and parts.netloc: return
        if parts.scheme or parts.netloc or parts.path.startswith('/'):
            errors.append(f'{source.relative_to(root)}: unexpected reference {v}');return
        resolved=(source.parent/unquote(parts.path)).resolve() if parts.path else source
        if resolved.is_dir(): resolved=resolved/'index.html'
        if not resolved.is_relative_to(root) or not resolved.is_file():
            errors.append(f'{source.relative_to(root)}: missing {v}');return
        if parts.fragment and resolved.suffix=='.html':
            d=data.get(resolved)
            if not d or unquote(parts.fragment) not in d.ids:
                errors.append(f'{source.relative_to(root)}: missing fragment {v}')
    for p,doc in data.items():
        if doc.h1!=1: errors.append(f'{p.relative_to(root)}: needs one h1')
        for k,n in doc.ids.items():
            if n>1: errors.append(f'{p.relative_to(root)}: duplicate id {k}')
        for _,_,v in doc.references:
            if v: test(p,v)
    raw=(root/'assets/search.js').read_text()
    search=json.loads(raw.removeprefix('window.CS5494_SEARCH = ').rstrip().removesuffix(';'))
    for item in search: test(root/'index.html',item['url'])
    patterns=re.compile(r'(?i)/Users/|[A-Z0-9._%+-]+@(?:my\.)?cityu\.(?:edu\.hk|hk)|ghp_[A-Za-z0-9]{20}|hf_[A-Za-z0-9]{20}|U0[A-Z][0-9]{6}|-----BEGIN .* PRIVATE KEY')
    for p in list(data)+[root/'assets/search.js']:
        if patterns.search(p.read_text()): errors.append(f'{p.relative_to(root)}: restricted strings found')
    if errors:
        print('\n'.join(errors),file=sys.stderr); return 1
    print(f'Checked {len(data)} pages, {sum(len(d.references) for d in data.values())} static references and {len(search)} search destinations.')
    return 0
if __name__=='__main__': sys.exit(main(Path(sys.argv[1]).resolve()))
