"""암호화된 노트(.vault)를 사이트가 읽는 vault.js로 옮긴다.

사용: python3 tools/embed_vault.py research.vault
암호는 묻지도 저장하지도 않는다. 이미 암호화된 파일을 그대로 옮길 뿐이다.
"""
import base64
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_bytes()
if source[:8] != b'RNVAULT1' or not 52 < len(source) <= 32 * 1024 * 1024:
    sys.exit('RNVAULT1 형식의 암호화 파일이 아님')
target = Path(__file__).resolve().parent.parent / 'vault.js'
target.write_text(f"window.NOTE_VAULT='{base64.b64encode(source).decode('ascii')}';\n", encoding='ascii')
print(f'{target.name} 저장, 암호문 {len(source):,}바이트')
