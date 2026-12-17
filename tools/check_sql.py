"""Independently verify selected claims in SQLite using only the bundled snapshot."""
import csv
import json
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def check(label, observed, expected):
    if observed != expected:
        raise ValueError(f'{label} yielded {observed!r}, expected {expected!r}')
    print(f'OK  {label}  {observed}')


def run():
    snapshot = json.loads((BASE/'data/reference.json').read_text(encoding='utf8'))
    connection = sqlite3.connect(':memory:')
    connection.executescript("""
        CREATE TABLE root(id INTEGER PRIMARY KEY, eco TEXT, version INTEGER);
        CREATE TABLE edge(id INTEGER, parent INTEGER, child INTEGER);
        CREATE INDEX by_parent ON edge(id,parent);
        CREATE TABLE component(version INTEGER PRIMARY KEY, repo INTEGER,
                               score REAL, advisory INTEGER, review REAL);
        CREATE TABLE shared(scope TEXT, name TEXT, repo TEXT, score REAL);
    """)
    for i, root in enumerate(snapshot['projects']):
        connection.execute('INSERT INTO root VALUES (?,?,?)', (i, root['eco'], root['root']))
        connection.executemany('INSERT INTO edge VALUES (?,?,?)',
                               [(i, a, b) for a, b in root['edges']])
    for i, (repo, advisory) in enumerate(snapshot['versions']):
        card = {} if repo is None else snapshot['repositories'][repo] or {}
        review = card.get('checks', {}).get('Code-Review')
        connection.execute('INSERT INTO component VALUES (?,?,?,?,?)',
                           (i, repo, card.get('score'), int(advisory), review))
    # UNION deduplicates paths and terminates even when a cycle is present.
    connection.executescript("""
        CREATE TABLE reached AS
        WITH RECURSIVE path(id,version) AS (
            SELECT id,version FROM root
            UNION
            SELECT p.id,e.child FROM path p JOIN edge e
                ON p.id=e.id AND p.version=e.parent
        )
        SELECT r.id,r.eco,base.score AS root_score,v.*
        FROM path p JOIN root r ON r.id=p.id
        JOIN component base ON base.version=r.version
        JOIN component v ON v.version=p.version
        WHERE p.version<>r.version;
    """)
    query = connection.execute
    check('Eligible roots', query('SELECT count(*) FROM root JOIN component USING(version) WHERE score>=7').fetchone()[0],37)
    check('Roots with edges, versions and mapped sources',
          query('SELECT count(distinct id),count(distinct version),count(distinct repo) FROM reached').fetchone(),
          (87,1363,824))
    check('Roots with either signal by ecosystem', query("""
          SELECT eco,count(distinct id) FROM reached
          WHERE root_score>=7 AND (score<5 OR advisory=1) GROUP BY eco ORDER BY eco
          """).fetchall(), [('go',3),('npm',5),('pypi',8)])
    check('Shared versions with a signal',query("""
          SELECT count(*) FROM (
             SELECT version FROM reached WHERE score<5 OR advisory=1
             GROUP BY version HAVING count(distinct id)>=2
          )""").fetchone()[0],193)
    for col, expected in [('version',(636,977)), ('repo',(508,653))]:
        check('Code review by '+col, query(f"""
              SELECT sum(review<5),count(*) FROM (
                 SELECT DISTINCT {col},review FROM reached WHERE review BETWEEN 0 AND 10
              )""").fetchone(), expected)
    # A published score can appear once per distinct package and version pair.
    connection.executescript("""
        CREATE VIEW weights AS
          SELECT repo, review, count(DISTINCT version) AS n
          FROM reached WHERE review BETWEEN 0 AND 10 GROUP BY repo, review;
    """)
    check('Most represented repository, versions and score',query("""
           SELECT n,review FROM weights ORDER BY n DESC LIMIT 1""").fetchone(),(108,9))
    check('Repositories mapped to multiple versions',query(
           'SELECT count(*) FROM weights WHERE n>1').fetchone()[0],104)
    check('Scores of zero, by version and by repository',query("""
           SELECT sum(n),count(*) FROM weights WHERE review=0
           """).fetchone(),(244,212))
    check('Omitting the largest contributor, low versions, all versions, low sources, all sources',
           query("""SELECT sum(n*(review<5)),sum(n),sum(review<5),count(*)
                    FROM weights WHERE n<(SELECT max(n) FROM weights)
                 """).fetchone(),(636,869,508,652))
    with (BASE/'results/shared_packages.csv').open(encoding='utf8',newline='') as handle:
        connection.executemany('INSERT INTO shared VALUES (?,?,?,?)',
             [(r['scope'],r['name'],r['repository'],float(r['score']) if r['score'] else None)
              for r in csv.DictReader(handle)])
    for scope,n in [('Exclude dev',24),('macOS arm64',17)]:
        check(scope+' common names',query('SELECT count(*) FROM shared WHERE scope=?',(scope,)).fetchone()[0],n)
        review = query("""
            SELECT count(*),round(sum(score),1),round(avg(score),2) FROM (
                SELECT DISTINCT repo,score FROM shared WHERE scope=? AND score IS NOT NULL
            )""",(scope,)).fetchone()
        check(scope+' repository count, sum and average',review,(12,66.1,5.51))
    connection.close()


if __name__ == '__main__':
    run()
