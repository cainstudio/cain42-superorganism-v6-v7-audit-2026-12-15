#!/usr/bin/env python3
"""Checks the public attestation without using any project verifier. Needs: pip install cryptography"""
import base64, hashlib, json, os
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
D = os.path.dirname(os.path.abspath(__file__)); raw = open(D + '/ATTESTATION.json', 'rb').read(); a = json.loads(raw); s = a['signature']
body = json.dumps({k: v for k, v in a.items() if k != 'signature'}, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
Ed25519PublicKey.from_public_bytes(base64.b64decode(s['public_key_b64'])).verify(base64.b64decode(s['signature_b64']), body); print('PASS signature is valid for the declared key')
dg = {l.split()[1]: l.split()[0] for l in open(D + '/Darla_Brown_DIGEST.sha256') if l.strip()}
assert dg['results/ATTESTATION.json'] == hashlib.sha256(raw).hexdigest(); print('PASS attestation matches its entry in the digest')
assert dg['results/EVALUATION.json'] == a['evidence']['results']['evaluation_json_sha256']; print('PASS evaluation hash agrees in both files')
print(f"NOTE {len(dg)} files are listed in the digest; 1 of them (ATTESTATION.json) is in the public deposit")
print('NOTE patch file listed in digest:', any('patch' in k for k in dg), '| deviations declared in attestation:', a['deviations'])
