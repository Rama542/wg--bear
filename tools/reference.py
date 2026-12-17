"""Prepare a de-identified projection of the published BEAR #94 snapshot.

This is a data transformation of fixed, hash-pinned research files. It performs
no scans. The original snapshot belongs to Anuragkumar-687/guac-inherited-risk.
See docs/UPSTREAM-LICENSE.txt and NOTICE.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
import sys

REV = 'b55ecac21090a35d4db5ae0b63edd624b47439cc'
BASE = f'https://raw.githubusercontent.com/Anuragkumar-687/guac-inherited-risk/{REV}/results-top50/'
DIGESTS = {
    'snapshot.json':'c0dc2abc2c172afd11cffcf804607157db6385a194fab516f60f92a3509351cc',
    'direct.json':'52919f5d5da9520ab1afa96077ce692c604d04fc37129091b464b9b1497f2b9c',
    'roots.lock.json':'e96e4d82e4195e5a4c3177ca8b7cef888050a38697942cd690ed2fec7b249d00'
}

def fetch(name):
    with urlopen(BASE+name, timeout=60) as f:
        content=f.read()
    if hashlib.sha256(content).hexdigest()!=DIGESTS[name]:
        raise ValueError('Unexpected upstream file '+name)
    return json.loads(content)

def transform():
    graph, direct, roots = [fetch(k) for k in DIGESTS]
    # The same package may resolve differently under two roots. Preserve origin.
    per_origin=defaultdict(set)
    for edge in graph['edges']:
        if edge['type']=='DIRECT':
            per_origin[edge['origin']].add((edge['from'],edge['to']))
    ids={key:i for i,key in enumerate(sorted(direct['vulns']))}
    repo_ids={repo:i for i,repo in enumerate(sorted(direct['scorecards']))}
    cards=[]
    for repo in repo_ids:
        item=direct['scorecards'][repo]
        cards.append(None if item is None else dict(score=item['score'],date=item['date'],checks=item['checks']))
    packages=[]
    for key in ids:
        if bool(graph['vulns'].get(key))!=bool(direct['vulns'][key]):
            raise ValueError('Source mismatch in published OSV flags')
        # GUAC maps source by versionless package URL. Keep versions for OSV.
        package_name=key.rsplit('@',1)[0]
        packages.append([repo_ids.get(graph['sources'].get(package_name)), bool(direct['vulns'][key])])
    if sum(r is not None for r,_ in packages)!=1335:
        raise ValueError('Unexpected mapping coverage for the fixed snapshot')
    scopes=[]
    for r in roots:
        # Exclude collection wrappers and synthetic nodes outside the published
        # version universe. Only root-reachable DIRECT paths enter analysis.
        edges=sorted([ids[a],ids[b]] for a,b in per_origin[r['origin']]
                     if a in ids and b in ids)
        scopes.append(dict(eco=r['ecosystem'],root=ids[r['purl']],edges=edges))
    return dict(revision=REV,projects=scopes,versions=packages,repositories=cards)

if __name__=='__main__':
    path=Path(sys.argv[1] if len(sys.argv)>1 else 'reference-copy.json')
    if path.exists():
        sys.exit('Choose a new path.')
    path.write_text(json.dumps(transform(),sort_keys=True,separators=(',',':'))+'\n', encoding='utf8')
    print('Reference projection written to',path)
