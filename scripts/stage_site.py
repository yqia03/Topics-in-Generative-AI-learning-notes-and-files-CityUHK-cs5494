"""Publish the public handbook and explicitly allowed course materials."""
from pathlib import Path
import json
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]).resolve()
if OUT == ROOT or OUT in ROOT.parents or ROOT in OUT.parents:
    raise SystemExit('Use an output directory outside the repository.')
OUT.mkdir(parents=True,exist_ok=True)
shutil.copyfile(ROOT/'index.html',OUT/'index.html')
for folder,exts in {
    'Lecture':{'.html'},'Assignment':{'.html'},'Project':{'.html'},'Tutorials':{'.html'},'References':{'.html'},
    'assets':{'.css','.js'},
}.items():
    for source in (ROOT/folder).rglob('*'):
        if not source.is_file() or source.suffix.lower() not in exts: continue
        if source.is_symlink() or not source.resolve().is_relative_to(ROOT/folder):
            raise SystemExit('Do not stage symlinks or paths outside the public tree.')
        target=OUT/source.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
allowed = json.loads((ROOT/'materials.json').read_text())
if len(set(allowed)) != len(allowed):
    raise SystemExit('Duplicate material in published allowlist.')
for relative in allowed:
    source=ROOT/relative
    parts=Path(relative).parts
    if (len(parts)!=3 or parts[0] not in {'Lecture','Assignment','Project','Tutorials'} or
        parts[1]!='materials' or source.suffix!='.pdf' or
        not source.resolve().is_relative_to(ROOT/parts[0]) or source.is_symlink() or
        not source.is_file() or not source.read_bytes().startswith(b'%PDF-')):
        raise SystemExit(f'Invalid public material: {relative}')
    target=OUT/relative
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(source,target)
(OUT/'.nojekyll').touch()
