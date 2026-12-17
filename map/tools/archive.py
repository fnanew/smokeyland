"""Save map images without losing old versions.

save_png() writes an image; if a different version is already there, the old
file is first copied to map/archive/<name>--<UTC date-time>.png.
"""
import io, os, shutil
from datetime import datetime, timezone

ARCHIVE = os.path.join(os.path.dirname(__file__), '..', 'archive')


def save_png(img, path, **kw):
    buf = io.BytesIO()
    img.save(buf, format='PNG', **kw)
    data = buf.getvalue()
    if os.path.exists(path):
        old = open(path, 'rb').read()
        if old == data:
            return
        os.makedirs(ARCHIVE, exist_ok=True)
        stamp = datetime.fromtimestamp(os.path.getmtime(path), timezone.utc).strftime('%Y%m%d-%H%M')
        stem = os.path.splitext(os.path.basename(path))[0]
        dest = os.path.join(ARCHIVE, f'{stem}--{stamp}.png')
        stored = [os.path.join(ARCHIVE, f) for f in os.listdir(ARCHIVE) if f.startswith(stem + '--')]
        if not os.path.exists(dest) and not any(open(f, 'rb').read() == old for f in stored):
            shutil.copyfile(path, dest)
    with open(path, 'wb') as f:
        f.write(data)
