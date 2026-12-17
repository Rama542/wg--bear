"""Offline BEAR applicant study. Run with Python 3.10 or newer."""
from collections import Counter, defaultdict, deque
from pathlib import Path
from statistics import mean
import hashlib
from urllib.parse import unquote
import argparse
import csv
import json

BASE=Path(__file__).resolve().parent
ECOS=('npm','pypi','go','all')
SCOPES=('All lockfile entries','Exclude dev','macOS arm64','Exclude dev and optional')
OWN_ROOTS={'MarketMind AI':('market','marketmind-ai@0.1.0'),'BikeSense':('bike','bikesense-frontend@2.0.0')}

def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))

def valid(x):
    return isinstance(x,(int,float)) and 0<=x<=10

def pct(num,den):
    return round(num*100/den,2) if den else None

def avg(values):
    observed=[x for x in values if valid(x)]
    return round(mean(observed),4) if observed else None

def groups(rows,scope):
    names=defaultdict(set)
    for row in rows:
        if scope!=SCOPES[0] and row.get('dev'):
            continue
        if scope==SCOPES[3] and row.get('optional'):
            continue
        if scope==SCOPES[2]:
            if 'darwin' not in row.get('os',['darwin']) or 'arm64' not in row.get('cpu',['arm64']):
                continue
        names[row['name']].add(row['version'])
    return names

def compare_sbom(project,rows):
    tag,root=OWN_ROOTS[project]
    sbom=read(BASE/'data'/'sbom'/(tag+'.cdx.json'))
    actual={unquote(c['purl'].split('?')[0][8:]) for c in sbom['components']
            if c.get('purl','').startswith('pkg:npm/')}
    if root not in actual:
        raise ValueError('Expected root absent from Syft output')
    actual.remove(root)
    expected={r['name']+'@'+r['version'] for r in rows if not r.get('dev')}
    if actual!=expected:
        raise ValueError('Syft disagrees with lockfile for '+project)
    return len(actual)

def project_analysis(obj):
    locks=obj['locks']
    index={(i['name'],i['version']):i['repository'] for i in obj['registry']}
    cards=obj['scores']
    root_rows=[]
    for key in OWN_ROOTS:
        info=locks[key]
        card=cards[info['repository']]
        root_rows.append(dict(project=key,lockfile_entries=len(info['rows']),
            syft_dependency_versions=compare_sbom(key,info['rows']),
            root_http=card['status'],root_score=card['score']))
    scopes=[]
    details=[]
    for scope in SCOPES:
        a,b=[groups(locks[key]['rows'],scope) for key in OWN_ROOTS]
        shared=sorted(a.keys() & b.keys())
        rows=[]
        for name in shared:
            versions=a[name]|b[name]
            repos={index.get((name,v)) for v in versions}
            repo=next(iter(repos)) if len(repos)==1 and None not in repos else None
            card=cards.get(repo,{})
            rows.append(dict(scope=scope,name=name,market_versions=' '.join(sorted(a[name])),
                bike_versions=' '.join(sorted(b[name])),same_version=bool(a[name]&b[name]),
                repository=repo,score=card.get('score'),score_date=card.get('date')))
        details.extend(rows)
        by_repo={r['repository']:r['score'] for r in rows if r['repository']}
        counted=[r for r in rows if valid(r['score'])]
        scopes.append(dict(scope=scope,shared_names=len(shared),
            shared_version=sum(r['same_version'] for r in rows),
            compiler_names=sum(n.startswith('@next/swc-') for n in shared),
            scored_names=len(counted),mapped_repos=len(by_repo),
            scored_repos=sum(valid(v) for v in by_repo.values()),
            next_names=sum(r['repository']=='vercel/next.js' for r in counted),
            name_mean=avg([r['score'] for r in counted]),repo_mean=avg(by_repo.values())))
    return dict(projects=root_rows,scopes=scopes),details

def distance(root,edges):
    """Shortest path inside one SBOM. Ignore repeats, self-edges and cycles."""
    links=defaultdict(set)
    for u,v in edges:
        links[u].add(v)
    queue=deque([root])
    seen={root:0}
    while queue:
        u=queue.popleft()
        for v in links[u]:
            if v not in seen:
                seen[v]=seen[u]+1
                queue.append(v)
    del seen[root]
    return seen

def check_rates(ecosystem,repo_ids,repos):
    """Compare the same mapped population under two weighting rules."""
    out=[]
    for method,ids in [('package_version',repo_ids),('repository',sorted(set(repo_ids)))]:
        cards=[repos[k] or {} for k in ids]
        names=sorted({key for c in cards for key in c.get('checks',{})})
        for name in names:
            obs=[c.get('checks',{}).get(name) for c in cards]
            known=[v for v in obs if valid(v)]
            low=sum(v<5 for v in known)
            out.append(dict(ecosystem=ecosystem,unit=method,check=name,below5=low,
                            measured=len(known),unknown=len(obs)-len(known),rate_pct=pct(low,len(known))))
    return out

def summarize(eco,rows,versions,scores,threshold=7,low=5,depth=None):
    candidate=[(root,ds) for root,ds in rows if valid(scores[root]) and scores[root]>=threshold]
    count=Counter()
    sharing=Counter()
    for root,ds in candidate:
        selected={n for n,d in ds.items() if depth is None or d<=depth}
        lower={n for n in selected if valid(scores[n]) and scores[n]<low}
        advisory={n for n in selected if versions[n][1]}
        flagged=lower|advisory
        unknown={n for n in selected if not valid(scores[n])}
        count['has_dependencies']+=bool(selected)
        count['with_low']+=bool(lower)
        count['with_osv']+=bool(advisory)
        count['with_both']+=bool(advisory and lower)
        count['with_either']+=bool(flagged)
        count['unresolved_only']+=bool(unknown and not flagged)
        count['transitive_only']+=bool(flagged and min(ds[n] for n in flagged)>1)
        sharing.update(flagged)
    n=len(candidate)
    return dict(ecosystem=eco,root_min=threshold,low_below=low,depth=depth or 'all',
        roots=len(rows),root_unknown=sum(not valid(scores[k]) for k,_ in rows),
        eligible=n,**{k:count[k] for k in ['has_dependencies','with_low','with_osv','with_both',
        'with_either','transitive_only','unresolved_only']},
        observed_pct=pct(count['with_either'],n),
        possible_pct=pct(count['with_either']+count['unresolved_only'],n),
        flagged_versions=len(sharing),shared_versions=sum(v>=2 for v in sharing.values()),
        max_roots_one_version=max(sharing.values(),default=0))

def cross_analysis(obj):
    versions=obj['versions']
    repos=obj['repositories']
    scores=[(repos[r] or {}).get('score') if r is not None else None for r,_ in versions]
    by_eco=defaultdict(list)
    for p in obj['projects']:
        row=(p['root'],distance(p['root'],p['edges']))
        by_eco[p['eco']].append(row)
        by_eco['all'].append(row)
    checks=[]
    coverage=[]
    sharing=[]
    sensitivity=[]
    defaults=[]
    tops=[]
    for eco in ECOS:
        rows=by_eco[eco]
        deps=set().union(*(set(ds) for _,ds in rows))
        occurrences=Counter()
        for _,ds in rows:
            occurrences.update(k for k in ds if versions[k][1] or (valid(scores[k]) and scores[k]<5))
        sharing.append(dict(ecosystem=eco,roots=len(rows),flagged_versions=len(occurrences),
                            shared_versions=sum(num>=2 for num in occurrences.values()),
                            max_roots_one_version=max(occurrences.values(),default=0)))
        mapped=[versions[n][0] for n in sorted(deps) if versions[n][0] is not None]
        rates=check_rates(eco,mapped,repos)
        checks.extend(rates)
        ranked=[r for r in rates if r['unit']=='repository' and r['measured']>=10]
        tops.extend(sorted(ranked,key=lambda r:(-r['below5']/r['measured'],-r['measured'],r['check']))[:3])
        coverage.append(dict(ecosystem=eco,roots=len(rows),nonempty=sum(bool(ds) for _,ds in rows),
            dependency_versions=len(deps),mapped_versions=len(mapped),
            scored_versions=sum(valid(scores[n]) for n in deps),mapped_repos=len(set(mapped)),
            scored_repos=sum(valid((repos[r] or {}).get('score')) for r in set(mapped))))
        for t in (6,7,8):
            for low in (4,5,6):
                for depth in (1,2,None):
                    record=summarize(eco,rows,versions,scores,t,low,depth)
                    sensitivity.append(record)
                    if (t,low,depth)==(7,5,None):
                        defaults.append(record)
    return dict(coverage=coverage,results=defaults,top_checks=tops,sharing=sharing),checks,sensitivity

def save_table(path,rows):
    with path.open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def verify():
    files=read(BASE/'data/sha256.json')
    for name,digest in files.items():
        if hashlib.sha256((BASE/'data'/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Input has changed: '+name)

def run(snapshot,out):
    verify()
    out.mkdir(exist_ok=True,parents=True)
    personal,details=project_analysis(read(snapshot))
    cross,checks,scenarios=cross_analysis(read(BASE/'data/reference.json'))
    for name,rows in [('project_scopes',personal['scopes']),('project_inventory',personal['projects']),
                      ('shared_packages',details),('coverage',cross['coverage']),('study',cross['results']),('sharing',cross['sharing']),
                      ('check_rates',checks),('sensitivity',scenarios)]:
        save_table(out/(name+'.csv'),rows)
    report=dict(personal=personal,reference=cross)
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('Local lockfiles: shared names | measured names | name mean | repository mean')
    for r in personal['scopes']:
        print(r['scope'],r['shared_names'],r['scored_names'],r['name_mean'],r['repo_mean'],sep=' | ')
    print('Reference sample: ecosystem | eligible | below 5 | public OSV | either | shared flagged versions')
    for r in cross['results']:
        print(' | '.join(str(r[k]) for k in ('ecosystem','eligible','with_low','with_osv','with_either','shared_versions')))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=BASE/'data/projects.json')
    parser.add_argument('--out',type=Path,default=BASE/'results')
    args=parser.parse_args()
    if args.snapshot.resolve()!=(BASE/'data/projects.json').resolve() and args.out.resolve()==(BASE/'results').resolve():
        parser.error('Choose --out NEW_DIRECTORY for refreshed inputs.')
    run(args.snapshot,args.out)
