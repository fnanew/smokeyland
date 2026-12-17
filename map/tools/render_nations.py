"""Render the political (nation) map of the 1910 world over the terrain.

Reads the numbered nation map drawn by the GM, the nation config (ids, names,
label points) and the terrain layers, and writes a coloured political map plus
data layers the bots can use.

    python3 map/tools/render_nations.py

Edit map/nations/nations-config.json to name nations, then run it again.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

import sys as _sys
_sys.path.insert(0, os.path.dirname(__file__))
from archive import save_png  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from generate_terrain import load_masks  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
CFG = os.path.join(ROOT, 'nations', 'nations-config.json')
OUT = os.path.join(ROOT, 'nations')
TER = os.path.join(ROOT, 'terrain')

HIGHLIGHT = {20: (160, 74, 70)}
UNCLAIMED = (232, 236, 240)
SEA = (74, 108, 146)
BG = (12, 14, 20)


def cdist(a, b):
    """Perceptual-ish RGB distance (redmean)."""
    r = (a[0] + b[0]) / 2
    d = [a[i] - b[i] for i in range(3)]
    return ((2 + r / 256) * d[0] ** 2 + 4 * d[1] ** 2 + (2 + (255 - r) / 256) * d[2] ** 2) ** 0.5


def assign_colours(ids, adj):
    import colorsys
    pool = []
    for i in range(240):
        h = (i * 0.618033988749895) % 1.0
        light = (0.64, 0.54, 0.71, 0.48, 0.60)[i % 5]
        sat = (0.22, 0.28, 0.17, 0.25)[(i // 5) % 4]
        rgb = tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb(h, light, sat))
        pool.append(rgb)
    fixed = dict(HIGHLIGHT)
    avoid = [SEA, UNCLAIMED, (60, 100, 160)] + list(fixed.values())
    pool = [c for c in pool if min(cdist(c, v) for v in avoid) > 45]
    colour = dict(fixed)
    for k in sorted(ids, key=lambda k: (-len(adj[k]), k)):
        if k in colour:
            continue
        def score(c):
            others = [v for j, v in colour.items() if j != k]
            near = [colour[j] for j in adj[k] if j in colour]
            s_all = min((cdist(c, v) for v in others), default=999)
            s_nb = min((cdist(c, v) for v in near), default=999)
            return min(s_all, s_nb / 1.6)
        best = max((c for c in pool if c not in colour.values()), key=score)
        colour[k] = best
    return colour


def draw_city(d, kind, x, y, z):
    if kind == 'capital':
        r = 11 * z
        import math
        pts = [(x + (r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5),
                y - (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
        d.polygon(pts, fill=(255, 214, 0), outline=(0, 0, 0), width=max(1, int(1.6 * z)))
    else:
        r = (6 if kind == 'major' else 4) * z
        fill = (255, 214, 0) if kind == 'major' else (245, 120, 20)
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(0, 0, 0), width=max(1, int(1.3 * z)))


def render_region(base, reg, cities, names, colour, cfg, S):
    k = reg['nation']
    z = reg['zoom']
    x0, y0, x1, y1 = (v * S for v in reg['box_world_2000'])
    img = base.crop((x0, y0, x1, y1)).resize(((x1 - x0) * z, (y1 - y0) * z), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    try:
        f_t = ImageFont.truetype('DejaVuSerif-Bold.ttf', 44)
        f_l = ImageFont.truetype('DejaVuSans.ttf', 22)
        f_c = ImageFont.truetype('DejaVuSans-Bold.ttf', 26)
    except OSError:
        f_t = f_l = f_c = ImageFont.load_default()
    rw = reg.get('railways')
    if rw:
        a = np.array(Image.open(os.path.join(ROOT, '..', rw['source'])).convert('RGB')).astype(int)
        b0 = np.array(Image.open(os.path.join(ROOT, '..', rw['blank'])).convert('RGB')).astype(int)
        m = (np.abs(a - b0).sum(2) > 30) & (np.abs(a - a.mean(2, keepdims=True)).max(2) < 12)
        m = ndi.binary_closing(ndi.binary_dilation(m, iterations=2), iterations=3)
        from skimage.morphology import skeletonize
        sk = skeletonize(m)
        ys, xs = np.where(sk)
        ox, oy = rw['origin_world_2000']; sc = rw['scale']
        px = ((ox + xs / sc) * S - x0) * z
        py = ((oy + ys / sc) * S - y0) * z
        rail = np.zeros((img.size[1], img.size[0]), bool)
        ok = (px >= 0) & (px < img.size[0]) & (py >= 0) & (py < img.size[1])
        rail[py[ok].astype(int), px[ok].astype(int)] = True
        rail = ndi.binary_closing(rail, iterations=2)
    if reg.get('rail_lines'):
        rimg = Image.new('L', img.size, 0)
        rd = ImageDraw.Draw(rimg)
        for line in reg['rail_lines']:
            rd.line([((x * S - x0) * z, (y * S - y0) * z) for x, y in line], fill=255, width=1)
        rail = np.array(rimg) > 0
    if rw or reg.get('rail_lines'):
        outer = ndi.binary_dilation(rail, iterations=3)
        inner = ndi.binary_dilation(rail, iterations=1)
        arr = np.array(img)
        arr[outer] = (245, 240, 225)
        arr[inner] = (35, 35, 35)
        img = Image.fromarray(arr)
        d = ImageDraw.Draw(img)
    for c in cities:
        if c['nation'] != k:
            continue
        cx, cy = (c['xy_world_2000'][0] * S - x0) * z, (c['xy_world_2000'][1] * S - y0) * z
        draw_city(d, c['type'], cx, cy, z * 0.55)
        if c.get('name'):
            d.text((cx + 18, cy - 16), c['name'], font=f_c, fill=(255, 255, 255), stroke_width=3, stroke_fill=(20, 20, 20))
    W, H = img.size
    full = Image.new('RGB', (W, H + 150), BG)
    full.paste(img, (0, 0))
    d2 = ImageDraw.Draw(full)
    title = names.get(k) or f'Nation {k}'
    d2.text((24, H + 14), f'{title} ({k})', font=f_t, fill=(240, 240, 240))
    x = 24
    for kind, label in (('capital', 'Capital'), ('major', 'Major city (~1M)'), ('city', 'City (200k to 800k)')):
        draw_city(d2, kind, x + 14, H + 104, 2.0)
        d2.text((x + 40, H + 91), label, font=f_l, fill=(220, 220, 220))
        x += 70 + int(d2.textlength(label, font=f_l))
    if reg.get('railways') or reg.get('rail_lines'):
        d2.line([(x, H + 104), (x + 34, H + 104)], fill=(245, 240, 225), width=8)
        d2.line([(x, H + 104), (x + 34, H + 104)], fill=(35, 35, 35), width=3)
        d2.text((x + 44, H + 91), 'Railway', font=f_l, fill=(220, 220, 220))
    slug = (names.get(k) or f'nation-{k}').lower().replace(' ', '-')
    save_png(full, os.path.join(OUT, f'{slug}-cities.png'), optimize=True)


def main():
    cfg = json.load(open(CFG))
    names = {n['id']: n.get('name') for n in cfg['nations']}

    # ---- segment the GM's numbered map
    src = np.array(Image.open(os.path.join(ROOT, '..', cfg['source'])).convert('RGB')).astype(int)
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    gray = (abs(r - g) < 20) & (abs(g - b) < 20) & (r > 100)
    lab, n = ndi.label(gray)
    comp = np.zeros(n + 1, int)
    for nat in cfg['nations']:
        for x, y in nat['label_points']:
            win = lab[max(0, y - 40):y + 40, max(0, x - 40):x + 40]
            ids, cnt = np.unique(win[win > 0], return_counts=True)
            if len(ids):
                comp[ids[np.argmax(cnt)]] = nat['id']
    src_nat = comp[lab]

    # ---- move onto the 2x world grid (4000 x 2000)
    inside, land, ocean, lake = load_masks(os.path.join(ROOT, 'world-1894.webp'))
    H, W = land.shape
    S = 2
    H2, W2 = H * S, W * S
    dx, dy = cfg['source_to_world']['dx'], cfg['source_to_world']['dy']
    nat = np.zeros((H2, W2), int)
    ys, xs = np.mgrid[0:H2, 0:W2]
    sy, sx = ys - dy, xs - dx
    ok = (sy >= 0) & (sy < src_nat.shape[0]) & (sx >= 0) & (sx < src_nat.shape[1])
    nat[ok] = src_nat[sy[ok], sx[ok]]
    landS = np.array(Image.fromarray(land.astype(np.uint8) * 255).resize((W2, H2), Image.BILINEAR)) > 127
    lakeS = np.array(Image.fromarray(lake.astype(np.uint8) * 255).resize((W2, H2), Image.BILINEAR)) > 127
    insideS = np.array(Image.fromarray(inside.astype(np.uint8) * 255).resize((W2, H2), Image.NEAREST)) > 127
    nat[~landS] = 0
    # fill border lines and slivers from the nearest nation; far land is unclaimed
    dist, (iy, ix) = ndi.distance_transform_edt(nat == 0, return_indices=True)
    fill = landS & (nat == 0) & (dist < 40)
    nat[fill] = nat[iy[fill], ix[fill]]
    # islands the GM map shows too small to read: give each whole island to the
    # nation whose label sits on or near it, else to a nation right next to it
    pts = np.array([(y + dy, x + dx, nat_['id']) for nat_ in cfg['nations'] for x, y in nat_['label_points']])
    il, ni = ndi.label(landS, structure=np.ones((3, 3)))
    has_nat = np.zeros(ni + 1, bool)
    has_nat[np.unique(il[nat > 0])] = True
    near_nat = landS & (dist < 80)
    for c in np.where(~has_nat[1:])[0] + 1:
        ys_, xs_ = np.where(il == c)
        if len(ys_) > 20000:
            continue  # large unlabelled land (the polar continent) stays unclaimed
        cy, cx = ys_.mean(), xs_.mean()
        dd = np.hypot(pts[:, 0] - cy, pts[:, 1] - cx)
        if dd.min() < 150:
            nat[il == c] = pts[np.argmin(dd), 2]
        elif near_nat[ys_, xs_].any():
            k = np.argmin(dist[ys_, xs_])
            nat[il == c] = nat[iy[ys_[k], xs_[k]], ix[ys_[k], xs_[k]]]
    nat[landS & (nat == 0)] = -1
    # smooth jaggies: majority vote in a small window, land only
    ids = sorted(k for k in np.unique(nat) if k > 0)
    score = np.full((H2, W2), -1.0); best = nat.copy()
    for k in ids:
        f = ndi.uniform_filter((nat == k).astype(float), 5)
        upd = landS & (f > score) & (nat != -1)
        best[upd] = k; score[upd] = f[upd]
    nat = np.where(landS & (nat != -1), best, nat)

    # small islands the GM drew on a regional map but the world coastline lacks
    for isl in cfg.get('extra_islands', []):
        ix_, iy_ = (v * S for v in isl['xy_world_2000'])
        rr = isl['radius_world_2000'] * S
        disk = (ys - iy_) ** 2 + (xs - ix_) ** 2 <= rr ** 2
        landS |= disk
        lakeS &= ~disk
        nat[disk] = isl['nation']

    # ---- colours: one distinct colour per nation, neighbours as far apart as possible
    adj = {k: set() for k in ids}
    for k in ids:
        ring = ndi.binary_dilation(nat == k, iterations=3) & (nat > 0) & (nat != k)
        for j in np.unique(nat[ring]):
            adj[k].add(int(j))
    colour = assign_colours(ids, adj)

    # ---- terrain shading
    elev = np.array(Image.open(os.path.join(TER, 'world-1910-elevation-m.png'))).astype(float)
    es = ndi.gaussian_filter(elev, 1.5)
    gy, gx = np.gradient(es)
    nx, ny = -gx / 450.0, -gy / 450.0
    shade = (nx * -0.6 + ny * -0.6 + 0.55) / (np.sqrt(nx ** 2 + ny ** 2 + 1) * np.sqrt(0.6 ** 2 * 2 + 0.55 ** 2))
    shade = shade / np.median(shade[land])
    shadeS = np.array(Image.fromarray(np.clip(shade * 100, 0, 255).astype(np.uint8)).resize((W2, H2), Image.BICUBIC)) / 100.0
    shadeS = np.clip(shadeS, 0.75, 1.15)

    col = np.zeros((H2, W2, 3))
    col[:] = SEA
    for k in ids:
        col[nat == k] = colour[k]
    col[nat == -1] = UNCLAIMED
    col = np.where(landS[..., None], col * shadeS[..., None], col)
    col[lakeS] = (110, 150, 190)
    col[~insideS] = BG
    img = np.clip(col, 0, 255).astype(np.uint8)

    # rivers (faint)
    riv = np.array(Image.open(os.path.join(TER, 'world-1910-rivers.png')).resize((W2, H2), Image.BILINEAR)) > 40
    riv = ndi.binary_dilation(riv) & landS
    img[riv] = (img[riv] * 0.55 + np.array([60, 100, 160]) * 0.45).astype(np.uint8)

    # borders and coast
    border = np.zeros((H2, W2), bool)
    for ax in (0, 1):
        d = np.diff(nat, axis=ax) != 0
        both = (np.take(nat, range(nat.shape[ax] - 1), axis=ax) != 0) & (np.take(nat, range(1, nat.shape[ax]), axis=ax) != 0)
        e = d & both
        if ax == 0:
            border[:-1] |= e; border[1:] |= e
        else:
            border[:, :-1] |= e; border[:, 1:] |= e
    coast = (landS | lakeS) ^ ndi.binary_erosion(landS | lakeS)
    img[coast] = (img[coast] * 0.3).astype(np.uint8)
    img[border] = (40, 34, 30)
    out = Image.fromarray(img)
    base = out.copy()
    d = ImageDraw.Draw(out)
    try:
        f_num = ImageFont.truetype('DejaVuSans-Bold.ttf', 30)
        f_name = ImageFont.truetype('DejaVuSerif-Bold.ttf', 40)
        f_small = ImageFont.truetype('DejaVuSans-Bold.ttf', 22)
        f_leg = ImageFont.truetype('DejaVuSans.ttf', 26)
        f_title = ImageFont.truetype('DejaVuSans-Bold.ttf', 30)
    except OSError:
        f_num = f_name = f_small = f_leg = f_title = ImageFont.load_default()

    # labels at the most interior point of each nation's largest piece
    data = []
    land_px = int((nat != 0).sum())
    for k in ids:
        m = nat == k
        pl, pn = ndi.label(m)
        sizes = ndi.sum(m, pl, range(1, pn + 1))
        main_piece = pl == (np.argmax(sizes) + 1)
        dt = ndi.distance_transform_edt(main_piece)
        cy, cx = np.unravel_index(np.argmax(dt), dt.shape)
        name = names.get(k)
        cfg_n = next(n_ for n_ in cfg['nations'] if n_['id'] == k)
        if cfg_n.get('name_xy_world_2000'):
            cx, cy = (v * S for v in cfg_n['name_xy_world_2000'])
        if name:
            for txt, font, oy in ((name, f_name, -12), (f'({k})', f_small, 28)):
                tw = d.textlength(txt, font=font)
                d.text((cx - tw / 2, cy + oy - 20), txt, font=font, fill=(255, 255, 255), stroke_width=3, stroke_fill=(40, 20, 20))
        else:
            txt = str(k)
            tw = d.textlength(txt, font=f_num)
            d.text((cx - tw / 2, cy - 17), txt, font=f_num, fill=(30, 30, 30), stroke_width=3, stroke_fill=(250, 250, 245))
        data.append({
            'id': int(k), 'name': name, 'rgb': [int(v) for v in colour[k]],
            'label_xy_world_2000': [int(cx // S), int(cy // S)],
            'land_share_percent': round(100 * int(m.sum()) / land_px, 2),
            'pieces': int(pn),
            'land_neighbours': sorted(adj[k]),
        })

    # cities on the world map
    cities = cfg.get('cities', [])
    for c in cities:
        draw_city(d, c['type'], c['xy_world_2000'][0] * S, c['xy_world_2000'][1] * S, 1.0)

    # regional maps
    for reg in cfg.get('regional_maps', []):
        render_region(base, reg, cities, names, colour, cfg, S)

    # legend strip: one numbered swatch per nation
    per_row = 12
    entries = [(colour[k], f'{k}' + (f'  {names[k]}' if names.get(k) else '')) for k in ids]
    entries += [(UNCLAIMED, 'Unclaimed'), ((60, 100, 160), 'Rivers')]
    rows = (len(entries) + per_row - 1) // per_row
    leg_h = 70 + rows * 44
    full = Image.new('RGB', (W2, H2 + leg_h), BG)
    full.paste(out, (0, 0))
    d2 = ImageDraw.Draw(full)
    d2.text((40, H2 + 14), 'World of 1910: nations', fill=(235, 235, 235), font=f_title)
    cw = (W2 - 80) // per_row
    for i, (c, t) in enumerate(entries):
        x = 40 + (i % per_row) * cw
        y = H2 + 62 + (i // per_row) * 44
        d2.rectangle([x, y, x + 46, y + 30], fill=c, outline=(200, 200, 200))
        d2.text((x + 58, y), t, fill=(220, 220, 220), font=f_leg)
    save_png(full, os.path.join(OUT, 'world-1910-nations.png'), optimize=True)

    # data: 2000 x 1000 index raster (0 sea, 255 unclaimed, else nation id)
    small = nat[::S, ::S].copy()
    small = np.where(small == -1, 255, small).astype(np.uint8)
    save_png(Image.fromarray(small), os.path.join(OUT, 'world-1910-nation-ids.png'))
    json.dump({'nations': data, 'id_raster': 'world-1910-nation-ids.png (0 sea, 255 unclaimed, otherwise nation id)'},
              open(os.path.join(OUT, 'world-1910-nations.json'), 'w'), indent=1)
    print(len(ids), 'nations;', 'unclaimed share', round(100 * (nat == -1).sum() / land_px, 1))


if __name__ == '__main__':
    main()
