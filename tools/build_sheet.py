"""200편 판정표를 암호문(sheet.js)으로 만든다.

사용: python3 tools/build_sheet.py 표본.json 열쇠.json
표본.json: {"total": 109135, "papers": [[제목, 링크], …], "key": [[논문 ID, 층, 시기, 모집단 N, 표본 n], …]}
열쇠.json: 판정용 k와 대조용 m. 없으면 새로 만들고, 있으면 다시 써서 이미 보낸 링크를 유지한다.
두 파일은 저장소에 넣지 않는다. 열쇠는 비공개 노트의 판정 링크에만 들어간다.
"""
import base64
import hashlib
import json
import os
import sys
import zlib
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

b64 = lambda b: base64.urlsafe_b64encode(b).decode('ascii').rstrip('=')
raw = lambda s: base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def seal(value, key, aad):
    pack = zlib.compressobj(9, zlib.DEFLATED, -15)
    body = pack.compress(json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()) + pack.flush()
    iv = os.urandom(12)
    return b64(iv + AESGCM(raw(key)).encrypt(iv, body, aad.encode()))


sample, store = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
papers, link, total = sample['papers'], sample['key'], sample['total']
if len(papers) != len(link) or len({r[0] for r in link}) != len(link):
    sys.exit('논문과 대조키의 수가 다르거나 중복이 있음')
if abs(sum(r[3] / r[4] for r in link) - total) > 1e-6:
    sys.exit('가중치의 합이 모집단 크기와 다름')
if store.exists():
    keys = json.loads(store.read_text())
else:
    keys = {'k': b64(os.urandom(32)), 'm': b64(os.urandom(32))}
    store.touch(0o600)
    store.write_text(json.dumps(keys))
ident = hashlib.sha256(json.dumps(papers, ensure_ascii=False).encode()).hexdigest()[:8]
sheet = {'id': ident, 'n': len(papers), 'total': total,
         'papers': seal(papers, keys['k'], 'papers:' + ident), 'key': seal(link, keys['m'], 'key:' + ident)}
target = Path(__file__).resolve().parent.parent / 'sheet.js'
target.write_text('window.JUDGE_SHEET=' + json.dumps(sheet) + ';\n', encoding='ascii')
print(f'{target.name} 저장, 논문 {len(papers)}편')
