"""Download the public FronkonGames CSV (large file; internet required)."""
from pathlib import Path
from urllib.request import urlopen
import shutil
import hashlib

URL = 'https://huggingface.co/datasets/FronkonGames/steam-games-dataset/resolve/main/games.csv'
path = Path(__file__).resolve().parent/'data'/'games.csv'
if __name__ == '__main__':
    path.parent.mkdir(exist_ok=True)
    temp = path.with_suffix('.part')
    try:
        with urlopen(URL, timeout=120) as response, temp.open('wb') as f:
            shutil.copyfileobj(response,f)
        temp.replace(path)
    except Exception:
        temp.unlink(missing_ok=True)
        raise
    with path.open('rb') as f: digest = hashlib.file_digest(f,'sha256').hexdigest()
    print(f'Downloaded {path.name}: {path.stat().st_size:,} bytes; SHA256 {digest}')
