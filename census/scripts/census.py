#!/usr/bin/env python3
"""Read-only census of every cloned public repository. Executes nothing from the repositories.
Usage: python3 -I census.py <clones> <out>"""
import sys, os, re, json, hashlib, subprocess, collections
C, OUT = sys.argv[1], sys.argv[2]
HEX = re.compile(r'^\\?([0-9a-fA-F]{64})\s+[* ]?(.+?)\s*$')
KIND = [('preregistration', re.compile(r'prereg', re.I)), ('timestamp_token', re.compile(r'\.tsr$')), ('verifier', re.compile(r'^verify.*\.py$|verify.*\.sh$|^check.*\.py$', re.I)),
        ('tests', re.compile(r'^test.*\.py$|tamper', re.I)), ('signature', re.compile(r'\.sig$|^SIGNATURE|signature', re.I)), ('manifest', re.compile(r'manifest|SHA256SUMS|MERKLE_ROOT', re.I)),
        ('raw_rows', re.compile(r'\.jsonl(\.gz)?$|\.csv$|raw', re.I)), ('correction', re.compile(r'correct|errat|supersed|retract', re.I)), ('limitations', re.compile(r'limitation|negative|failure', re.I)),
        ('source', re.compile(r'\.(py|c|rs|ts|js|go|cpp|sh)$'))]
STUDY = re.compile(r'\b(E\d{2,4}[A-Z]{0,2}|KSR-?\d+[A-Z]{0,2}|RSI-(?:SO|ELC|HO|INV|META)-?\d+|HO-?\d+|LINEAGE-?\d|DISCOP-?\d|IGNITION-?\d|EXTBENCH-RSI-\d|HDA-?\d|PGI-?\d*|LIB-?\d)\b')
VERD = re.compile(r'\b((?:[A-Z][A-Z0-9]+_){1,}[A-Z0-9]+|NOT SUPPORTED|SUPPORTED|NULL|REFUTED|INCONCLUSIVE)\b')
VKEY = ('SUPPORT', 'EFFECT', 'NULL', 'REFUT', 'INCONCL', 'FAIL', 'NOT_', 'PASS', 'COMPUTE', 'PARTIAL', 'CONFIRM', 'BEATS', 'GAIN', 'REPRODUCED')
SECRET = [('private_key_pem', re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----\s*\n[A-Za-z0-9+/=\n]{40,}')), ('github_token', re.compile(rb'\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}')),
          ('aws_key', re.compile(rb'\bAKIA[0-9A-Z]{16}\b')), ('sk_key', re.compile(rb'\bsk-(?:ant-|proj-|live_)?[A-Za-z0-9_\-]{32,}')), ('stripe', re.compile(rb'\b[sr]k_live_[A-Za-z0-9]{20,}')),
          ('zenodo_or_bearer', re.compile(rb'(?i)bearer\s+[A-Za-z0-9_\-\.]{40,}')), ('password_assign', re.compile(rb'(?i)(?:password|passwd|secret_key)["\']?\s*[:=]\s*["\'][^"\'\s{}<>$]{10,}["\']'))]
CLAIM = [('external_replications', re.compile(r'(?:independent\s+)?external(?: scientific)? replications?[^0-9\n]{0,25}?\b(\d+)\b', re.I)), ('agi_positive', re.compile(r'\bAGI\b[^.\n]{0,20}\b(?:achieved|established|confirmed)\b', re.I)),
         ('level_e_positive', re.compile(r'Level[- ]E\b[^.\n]{0,20}\b(?:achieved|established|reached)\b', re.I)), ('superlative', re.compile(r"world'?s (?:first|largest|most)|world[- ]leading|largest publisher", re.I)), ('verified_independent', re.compile(r'independently (?:verified|replicated|reproduced)', re.I))]
NEG = re.compile(r"\b(?:not|no|never|0|zero|without|isn't|does not|cannot|nor|neither|unless|pending|if|until|would)\b", re.I)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

def git(d, *a): return subprocess.run(['git', '-C', d, *a], capture_output=True, text=True).stdout.strip()

def tsr_time(p):
    r = subprocess.run(['openssl', 'ts', '-reply', '-in', p, '-text'], capture_output=True, text=True)
    m = re.search(r'Time stamp: (.+)', r.stdout); g = 'Status: Granted' in r.stdout
    return (m.group(1) if m else None), g

meta = {r['name']: r for r in map(json.loads, open(OUT + '/repos.jsonl'))}
rows, byhash, secrets, ts_all = [], collections.defaultdict(list), [], []
for n in sorted(meta):
    d = f'{C}/{n}'; files = []
    if os.path.isdir(d):
        for r, ds, fs in os.walk(d):
            if '.git' in ds: ds.remove('.git')
            files += [os.path.relpath(os.path.join(r, f), d) for f in fs if not os.path.islink(os.path.join(r, f))]
    kinds = collections.Counter(); man = collections.Counter(); bad = []; texts = []; hs = {}; tsl = []
    for f in files:
        b = os.path.basename(f); p = f'{d}/{f}'
        for k, rx in KIND: kinds[k] += bool(rx.search(b))
        data = open(p, 'rb').read(); hs[f] = hashlib.sha256(data).hexdigest()
        if len(data) > 2000: byhash[hs[f]].append(f'{n}/{f}')
        if len(data) < 5_000_000:
            for k, rx in SECRET:
                m = rx.search(data)
                if m: secrets.append(dict(repo=n, path=f, kind=k, offset=m.start(), context_is_example=bool(re.search(rb'(?i)example|dummy|changeme|placeholder|test|your[-_ ]', data[max(0, m.start()-60):m.end()+30]))))
        if b.endswith('.tsr'):
            t, g = tsr_time(p); tsl.append(dict(path=f, time=t, granted=g))
    for f in files:
        if re.search(r'(SHA256SUMS?|MANIFEST)(\.txt|\.sha256)?$|\.sha256$', os.path.basename(f), re.I) and not f.endswith('.json'):
            ents = [HEX.match(l) for l in open(f'{d}/{f}', errors='replace')]; ents = [e for e in ents if e]
            if not ents: continue
            base = os.path.dirname(f); best = None
            for root in {base, ''}:
                c = collections.Counter(); bb = []
                for e in ents:
                    q = os.path.normpath(os.path.join(root, e.group(2).lstrip('./') if not e.group(2).startswith('..') else e.group(2)))
                    s = 'missing' if q not in hs else 'match' if hs[q] == e.group(1).lower() else 'mismatch'; c[s] += 1
                    if s != 'match': bb.append((s, q))
                if best is None or c['match'] > best[0]['match']: best = (c, bb)
            man['manifests'] += 1; man['clean'] += (best[0]['mismatch'] + best[0]['missing'] == 0)
            for k in ('match', 'missing', 'mismatch'): man[k] += best[0][k]
            if best[0]['mismatch'] or best[0]['missing']: bad.append(dict(manifest=f, **best[0], examples=[list(x) for x in best[1][:4]]))
    rd = next((f for f in files if f.lower() == 'readme.md'), None); txt = open(f'{d}/{rd}', errors='replace').read() if rd else ''
    allmd = txt
    for f in files:
        if f.lower().endswith('.md') and f != rd and f.count('/') <= 2: allmd += '\n' + open(f'{d}/{f}', errors='replace').read()[:60000]
    cl = {}
    for k, rx in CLAIM:
        for m in rx.finditer(txt):
            s = max(txt.rfind('\n', 0, m.start()) + 1, m.start() - 160); ctx = txt[s:m.end() + 80].split('\n')[0] if 0 else txt[s:m.end() + 80].replace('\n', ' ')
            if k == 'external_replications':
                if m.group(1) != '0': cl.setdefault(k, []).append(ctx)
            elif not NEG.search(ctx): cl.setdefault(k, []).append(ctx)
    g = meta[n]
    rows.append(dict(repo=n, url=f'https://github.com/cainstudio/{n}', commit=git(d, 'rev-parse', 'HEAD') if files else None, commit_date=git(d, 'log', '-1', '--format=%cI') if files else None, created=g['created_at'], pushed=g['pushed_at'],
        description=g['description'], files=len(files), bytes=sum(os.path.getsize(f'{d}/{f}') for f in files), kinds={k: v for k, v in kinds.items() if v}, manifest_check=dict(man), manifest_problems=bad[:10], timestamps=tsl,
        study_ids=[x for x, _ in collections.Counter(STUDY.findall(n.upper().replace('-', ' ').replace('STUDY', '') + ' ' + txt[:20000])).most_common(8)],
        verdict_tokens=[x for x, _ in collections.Counter(v for v in VERD.findall(allmd) if any(k in v for k in VKEY)).most_common(12)],
        status_line=bool(re.search(r'AGI:?\**\s*NOT[ _]ESTABLISHED', txt)), claims_to_check={k: v[:3] for k, v in cl.items()}))
    ts_all += [dict(repo=n, **t) for t in tsl]
json.dump(rows, open(OUT + '/repo_census.json', 'w'), indent=0); json.dump(secrets, open(OUT + '/secret_scan_PRIVATE.json', 'w'), indent=1)
dup = {h: v for h, v in byhash.items() if len({x.split('/')[0] for x in v}) > 1}
json.dump({h: v[:12] for h, v in sorted(dup.items(), key=lambda kv: -len(kv[1]))[:400]}, open(OUT + '/duplicates_top400.json', 'w'), indent=0)
t = collections.Counter()
for r in rows:
    for k, v in r['manifest_check'].items(): t[k] += v
print('repos', len(rows), 'files', sum(r['files'] for r in rows), 'GB', round(sum(r['bytes'] for r in rows) / 1e9, 2)); print('manifests', dict(t), 'repos with a problem', sum(bool(r['manifest_problems']) for r in rows))
print('kinds (repos having)', dict(collections.Counter(k for r in rows for k in r['kinds']))); print('timestamps', len(ts_all), 'granted', sum(x['granted'] for x in ts_all)); print('cross-repo duplicate files', len(dup))
print('secrets', collections.Counter((s['kind'], s['context_is_example']) for s in secrets)); print('status line', sum(r['status_line'] for r in rows)); print('claims', collections.Counter(k for r in rows for k in r['claims_to_check']))
