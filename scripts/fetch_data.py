"""Download pinned, public EHT data and check SHA-256 integrity."""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
COMMIT='27ae76aacb9067a83388395c3826012b97aac371'
BASE=f'https://raw.githubusercontent.com/eventhorizontelescope/2019-D01-01/{COMMIT}/'
def main():
    manifest=json.loads((ROOT/'data'/'provenance.json').read_text())
    for item in manifest['files']:
        path=ROOT/'data'/item['name']
        if not path.exists():
            with urllib.request.urlopen(BASE+item['source_path'],timeout=60) as response:
                payload=response.read()
            if hashlib.sha256(payload).hexdigest()!=item['sha256']:raise ValueError('Download hash mismatch')
            path.write_bytes(payload)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:raise ValueError(f'Hash mismatch: {path}')
        print('Verified',path.name)
if __name__=='__main__':main()
