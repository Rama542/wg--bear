"""Optional exact Syft reproduction, using only the two pinned lockfiles."""
import hashlib
import json
from pathlib import Path
import os
import subprocess
import tempfile
import sys
from urllib.parse import unquote
from refresh import SOURCES, download

def packages(doc):
    return {unquote(c['purl'].split('?')[0]) for c in doc['components'] if c.get('purl','').startswith('pkg:npm/')}

if __name__=='__main__':
    binary=sys.argv[1] if len(sys.argv)>1 else 'syft'
    env=dict(os.environ,SYFT_CHECK_FOR_APP_UPDATE='false')
    for tag,params in zip(('market','bike'),SOURCES.values()):
        repo,commit,rel,checksum=params
        data=download(f'https://raw.githubusercontent.com/{repo}/{commit}/{rel}')
        if hashlib.sha256(data).hexdigest()!=checksum:
            raise ValueError('Source digest mismatch')
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'package-lock.json').write_bytes(data)
            output=subprocess.check_output([binary,'scan','dir:.','-q','-o','cyclonedx-json@1.6'],cwd=folder,env=env)
        fresh=packages(json.loads(output))
        source=Path(__file__).resolve().parents[1]/'data'/'sbom'/(tag+'.cdx.json')
        saved=packages(json.loads(source.read_text(encoding='utf8')))
        if fresh!=saved:
            raise ValueError(tag+' component lists differ from Syft 1.57.2')
        print(tag, len(fresh), 'npm components including the project. Verified.')
