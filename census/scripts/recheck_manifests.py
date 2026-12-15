"""Second look at every manifest problem, with exact paths. Writes census/manifest_recheck.json"""
import json, os, re, hashlib
C = 'clones/'; HEX = re.compile(r'^\\?([0-9a-fA-F]{64})\s+[* ]?(.+?)\s*$'); out = []; h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
for r in json.load(open('census/repo_census.json')):
    for m in r['manifest_problems']:
        root = C + r['repo']; mp = os.path.join(root, m['manifest']); base = os.path.dirname(mp); res = dict(repo=r['repo'], manifest=m['manifest'], match=0, mismatch=[], missing=[])
        for l in open(mp, errors='replace'):
            g = HEX.match(l.rstrip('\n'))
            if not g: continue
            q = g[2]; q = q[2:] if q.startswith('./') else q; c = [p for p in (os.path.join(base, q), os.path.join(root, q)) if os.path.isfile(p)]
            if not c: res['missing'].append(q)
            elif any(h(p) == g[1].lower() for p in c): res['match'] += 1
            else: res['mismatch'].append(q)
        out.append(res)
json.dump(out, open('census/manifest_recheck.json', 'w'), indent=0)
print(len(out), 'manifests with a problem at first;', sum(not(x['missing'] or x['mismatch']) for x in out), 'are clean on exact paths; mismatched files', sum(len(x['mismatch']) for x in out), 'missing files', sum(len(x['missing']) for x in out))
for x in out:
    if x['mismatch']: print(x['repo'], x['manifest'], x['mismatch'][:8], len(x['missing']))
