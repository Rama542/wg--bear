"""Refresh metadata for two fixed public npm lockfiles. Reads JSON only.

Use a separate output file so published results remain reproducible.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

SOURCES = {
    'MarketMind AI': ('Rama542/Ai-demand-forecasting', 'fc3660ac7de8ce177248bd3df272323a5a71f5c2', 'package-lock.json',
                      'e0afa9b07acedf545e550ebff88647ce64f8c47c191d9d34fcb50ec9a059e99e'),
    'BikeSense': ('Ram04102007/Bike-Sense', 'a693bfcbf9658ec52a716e269a7c7383a006c0b2', 'frontend/package-lock.json',
                  '0bdb4ff81a527a675e125821786cafe561130c7b7c5ec9db53326d1992497d1a')
}

def download(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'BEAR-lockfile-study/1.0'}),timeout=30) as f:
                return f.read()
        except HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt==2:
                raise
        except (TimeoutError, URLError):
            if attempt==2:
                raise
        time.sleep(2**attempt)

def lockfile(params):
    repo,commit,rel,checksum=params
    url=f'https://raw.githubusercontent.com/{repo}/{commit}/{rel}'
    blob=download(url)
    if hashlib.sha256(blob).hexdigest()!=checksum:
        raise ValueError('Lockfile digest mismatch')
    lock=json.loads(blob)
    if lock['lockfileVersion']!=3:
        raise ValueError('Expected lockfile v3')
    rows=[]
    for path,p in sorted(lock['packages'].items()):
        if not path:
            continue
        name=p.get('name') or path.rsplit('node_modules/',1)[-1]
        rows.append(dict(name=name,version=p['version'],**{k:p[k] for k in ('os','cpu','dev','optional','devOptional') if k in p}))
    return dict(repository=repo,commit=commit,url=url,sha256=checksum,rows=rows)

def github(url):
    if isinstance(url,dict):
        url=url.get('url')
    match=re.fullmatch(r'(?:(?:git\+)?(?:https?|git|ssh)://(?:git@)?github\.com[/:]|git@github\.com:|github:)([\w.-]+/[\w.-]+?)(?:\.git)?/?',url or '',re.I)
    return match[1] if match else None

def metadata(pair):
    name,version=pair
    url='https://registry.npmjs.org/'+quote(name,safe='@')+'/'+quote(version,safe='')
    record=json.loads(download(url))
    if (record.get('name'),record.get('version'))!=pair:
        raise ValueError('Registry mismatch')
    return dict(name=name,version=version,url=url,repository=github(record.get('repository')))

def result(repo):
    url='https://api.securityscorecards.dev/projects/github.com/'+repo
    try:
        v=json.loads(download(url))
    except HTTPError as e:
        if e.code==404:
            return repo,dict(url=url,status=404,score=None)
        raise
    if v['repo']['name'].lower()!='github.com/'+repo.lower():
        raise ValueError('Scorecard source mismatch')
    return repo,dict(url=url,status=200,date=v['date'],commit=v['repo']['commit'],score=v['score'],
                     tool=v['scorecard']['version'],checks={x['name']:x['score'] for x in v['checks'] if x['name'] in ('Code-Review','License','Maintained')})

def collect():
    when=datetime.now(timezone.utc).isoformat(timespec='seconds')
    locks={key:lockfile(params) for key,params in SOURCES.items()}
    sets=[{i['name'] for i in x['rows']} for x in locks.values()]
    common=sets[0]&sets[1]
    pairs=sorted({(i['name'],i['version']) for x in locks.values() for i in x['rows'] if i['name'] in common})
    with ThreadPoolExecutor(max_workers=4) as pool:
        manifest=list(pool.map(metadata,pairs))
        repos=sorted({x['repository'] for x in manifest if x['repository']}|{x['repository'] for x in locks.values()})
        scores=dict(pool.map(result,repos))
    return dict(queried_utc=when,locks=locks,registry=manifest,scores=scores)

if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python3 tools/refresh.py new-snapshot.json')
    path=Path(sys.argv[1])
    if path.exists():
        sys.exit('Choose a new path. Existing evidence is preserved.')
    obj=collect()
    path.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n',encoding='utf8')
    print('Wrote',path,len(obj['registry']),'registry entries,',len(obj['scores']),'repository lookups')
