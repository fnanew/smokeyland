"""Generate terrain, climate, biomes and rivers for the 1910 world map.

Reads the blank coastline map and writes rendered and data layers.
Deterministic for a given --seed.

    python3 map/tools/generate_terrain.py --src map/world-1894.webp --out map/terrain
"""
import argparse, heapq, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

import sys as _sys
_sys.path.insert(0, os.path.dirname(__file__))
from archive import save_png  # noqa: E402

# ----------------------------------------------------------------- masks
def load_masks(path):
    a = np.array(Image.open(path).convert('RGB')).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gray = (abs(r - g) < 14) & (abs(g - b) < 14) & (r > 110)
    blue = b > r + 35
    H, W = r.shape
    known = gray | blue
    inside = np.zeros((H, W), bool)
    for y in range(H):
        xs = np.where(known[y])[0]
        if len(xs):
            inside[y, xs[0]:xs[-1] + 1] = True
    dg = ndi.distance_transform_edt(~gray)
    db = ndi.distance_transform_edt(~blue)
    land = inside & (gray | ((~blue) & (dg <= db)))
    water = inside & ~land
    lab, n = ndi.label(water)
    sizes = ndi.sum(water, lab, range(1, n + 1))
    ocean = lab == (np.argmax(sizes) + 1)
    lake = water & ~ocean
    return inside, land, ocean, lake


# ----------------------------------------------------------------- noise
def fbm(rng, shape, sigmas, weights):
    out = np.zeros(shape)
    for s, w in zip(sigmas, weights):
        n = ndi.gaussian_filter(rng.standard_normal(shape), s, mode='wrap')
        out += w * n / n.std()
    return out / sum(weights)


# ----------------------------------------------------------------- climate helpers
# Effective latitude by row: equator sits in the northern continent, the
# central sea is at Mediterranean latitudes and the south is polar.
LAT_Y = [0, 380, 720, 800, 870, 1000]
LAT_V = [72, 0, -36, -52, -64, -90]
TEMP_LAT = [0, 20, 30, 40, 50, 60, 70, 80, 90]
TEMP_VAL = [27, 25, 21, 16, 9, 2, -8, -22, -34]

BIOMES = [
    # id, name, colour
    (0, 'Ocean', (62, 98, 140)),
    (1, 'Ice sheet', (240, 244, 248)),
    (2, 'Tundra', (178, 186, 160)),
    (3, 'Boreal forest (taiga)', (74, 110, 82)),
    (4, 'Cold steppe', (186, 180, 136)),
    (5, 'Temperate forest', (88, 140, 72)),
    (6, 'Temperate grassland', (172, 188, 110)),
    (7, 'Mediterranean scrub', (164, 166, 92)),
    (8, 'Desert', (226, 204, 150)),
    (9, 'Savanna', (200, 186, 104)),
    (10, 'Subtropical forest', (98, 152, 76)),
    (11, 'Tropical rainforest', (40, 112, 52)),
    (12, 'Wetland', (96, 140, 120)),
    (13, 'Mountains', (140, 124, 108)),
    (14, 'Snow-capped peaks', (226, 226, 230)),
    (15, 'Lake', (88, 136, 182)),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='map/world-1894.webp')
    ap.add_argument('--out', default='map/terrain')
    ap.add_argument('--seed', type=int, default=1910)
    ap.add_argument('--scale', type=int, default=2, help='render upscale')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    inside, land, ocean, lake = load_masks(args.src)
    H, W = land.shape
    water = ocean | lake
    yy, xx = np.mgrid[0:H, 0:W]

    # ------------------------------------------------------------- elevation (0..1 on land)
    dcoast = ndi.distance_transform_edt(land)
    dsea = ndi.distance_transform_edt(~ocean)  # distance from ocean for land
    base = 1 - np.exp(-dcoast / 55.0)
    hills = fbm(rng, (H, W), [6, 14, 30, 60], [0.15, 0.3, 0.6, 1.0])
    # ridged noise for mountain chains, gated by a large-scale "tectonic" field
    rn = fbm(rng, (H, W), [26, 50], [1.0, 0.5])
    ridge = ndi.gaussian_filter((1 - np.abs(np.tanh(rn * 1.3))) ** 2, 4)
    gate = fbm(rng, (H, W), [80, 140], [0.6, 1.0])
    gate = np.clip((gate - 0.35) / 0.8, 0, 1)
    ridge2 = (1 - np.abs(np.tanh(fbm(rng, (H, W), [3, 7], [0.5, 1.0]) * 1.5))) ** 2
    mountains = gate * ridge * (0.55 + 0.45 * ridge2) * np.clip(dcoast / 15.0, 0, 1)
    e = 0.30 * base + 0.12 * np.clip(hills * 0.5 + 0.5, 0, 1) + 0.75 * mountains
    e = np.clip(e, 0, None)
    e = e / np.percentile(e[land], 99.7)
    e = np.clip(e, 0, 1)
    e[~land] = 0
    elev_m = np.where(land, 20 + 4800 * e ** 1.7, 0.0)
    depth = np.where(ocean, 1 - np.exp(-ndi.distance_transform_edt(~(land | lake)) / 9.0), 0)

    # ------------------------------------------------------------- latitude & temperature
    lat = np.interp(yy + 0.5, LAT_Y, LAT_V)
    t_lat = np.interp(np.abs(lat), TEMP_LAT, TEMP_VAL)
    # warm central sea between the three big continents
    lab, n = ndi.label(land, structure=np.ones((3, 3)))
    sizes = ndi.sum(land, lab, range(1, n + 1))
    big = np.argsort(-sizes)[:3] + 1
    near_all = np.ones((H, W), bool)
    for k in big:
        near_all &= ndi.distance_transform_edt(lab != k) < 330
    warm_sea = ocean & near_all
    warm_f = ndi.gaussian_filter(warm_sea.astype(float), 45)
    warm_f = np.clip(warm_f / max(warm_f.max(), 1e-6) * 1.4, 0, 1)
    temp = t_lat + 2.5 * warm_f - 6.5 * elev_m / 1000.0
    temp += 3.0 * fbm(rng, (H, W), [8, 30, 70, 140], [0.15, 0.4, 0.8, 1.0])
    # polar continent interior is colder than its coast (ice sheet)
    temp -= np.where(lat < -60, np.clip(dsea / 60.0, 0, 1) * 8, 0)

    # ------------------------------------------------------------- moisture
    wet = np.zeros((H, W))
    for y in range(H):
        la = lat[y, 0]
        a = abs(la)
        from_west = 30 <= a < 60
        row_land = land[y]
        if not row_land.any():
            continue
        xs = range(W) if from_west else range(W - 1, -1, -1)
        m = 1.0
        prev = 0.0
        for x in xs:
            if not inside[y, x]:
                continue
            if water[y, x]:
                m = min(1.0, m + (0.08 if ocean[y, x] else 0.03))
                prev = 0.0
                continue
            ev = e[y, x]
            lift = max(0.0, ev - prev) * 60
            rain = m * (0.012 + lift)
            rain = min(rain, m)
            wet[y, x] = rain
            m -= rain * 0.85
            prev = ev
    wet = ndi.gaussian_filter(wet, 6)
    wet = wet / np.percentile(wet[land], 95)
    coast_m = np.exp(-dsea / 140.0)
    band = np.interp(np.abs(lat), [0, 10, 20, 27, 35, 45, 60, 75, 90],
                     [1.45, 1.3, 0.75, 0.42, 0.65, 1.0, 0.95, 0.55, 0.35])
    precip = (0.55 * np.clip(wet, 0, 1.6) + 0.45 * coast_m) * band
    precip *= np.exp(0.25 * fbm(rng, (H, W), [35, 80], [0.5, 1.0]))
    precip += 0.35 * warm_f * coast_m  # moist sea breezes around the warm sea

    if os.environ.get('DIAG'):
        for nm, f in (('T', temp), ('P', precip), ('E', elev_m)):
            v = np.where(land, f, np.nan); lo, hi = np.nanpercentile(v, 1), np.nanpercentile(v, 99)
            Image.fromarray((np.nan_to_num((v - lo) / (hi - lo), nan=0).clip(0, 1) * 255).astype(np.uint8)).resize((1000, 500)).save('/tmp/gen/diag_' + nm + '.png')
            print(nm, np.nanpercentile(v, [5, 25, 50, 75, 95]).round(2))
    # ------------------------------------------------------------- drainage (priority flood)
    route = elev_m + 200 * base + 45 * fbm(rng, (H, W), [2, 5, 12], [0.3, 0.6, 1.0])
    filled = np.where(land, route, 0.0)
    recv = -np.ones(H * W, np.int64)
    visited = ~land.copy()
    landflat = land.ravel()
    heap = []
    edge = land & ndi.binary_dilation(water, structure=np.ones((3, 3)))
    for y, x in zip(*np.where(edge)):
        i = y * W + x
        heapq.heappush(heap, (filled[y, x], i))
        visited[y, x] = True
        # receiver: an adjacent water cell
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy2, xx2 = y + dy, x + dx
                if 0 <= yy2 < H and 0 <= xx2 < W and water[yy2, xx2]:
                    recv[i] = yy2 * W + xx2
    order = []
    fflat = filled.ravel()
    vflat = visited.ravel()
    nbrs = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while heap:
        h, i = heapq.heappop(heap)
        order.append(i)
        y, x = divmod(i, W)
        for dy, dx in nbrs:
            y2, x2 = y + dy, x + dx
            if 0 <= y2 < H and 0 <= x2 < W:
                j = y2 * W + x2
                if not vflat[j]:
                    vflat[j] = True
                    fflat[j] = max(fflat[j], h + 0.01)
                    recv[j] = i
                    heapq.heappush(heap, (fflat[j], j))
    # steepest descent on the filled surface (the flood parent is only a fallback)
    F = fflat.reshape(H, W).copy()
    F[~land] = -1e9
    Fp = np.pad(F, 1, constant_values=-1e9)
    best = np.zeros((H, W)); bidx = -np.ones((H, W), np.int64)
    for dy, dx in nbrs:
        nb = Fp[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
        dist = np.hypot(dy, dx)
        drop = (F - nb) / dist
        drop = np.where(np.isfinite(drop), drop, 0)
        yy2 = np.clip(yy + dy, 0, H - 1); xx2 = np.clip(xx + dx, 0, W - 1)
        better = (drop > best) & (yy + dy >= 0) & (yy + dy < H) & (xx + dx >= 0) & (xx + dx < W)
        best = np.where(better, drop, best)
        bidx = np.where(better, yy2 * W + xx2, bidx)
    sd = bidx.ravel()
    use = landflat & (sd >= 0)
    recv = np.where(use, sd, recv)
    lidx = np.where(landflat)[0]
    order = lidx[np.argsort(fflat[lidx], kind='stable')]
    pflat = np.clip(precip, 0.02, None).ravel()
    # snow and ice feed rivers poorly
    pflat = pflat * np.where(temp.ravel() < -6, 0.15, 1.0)
    acc = np.where(landflat, pflat, 0.0)
    for i in reversed(order):
        r = recv[i]
        if r >= 0 and landflat[r]:
            acc[r] += acc[i]
    acc2 = acc.reshape(H, W)

    # ------------------------------------------------------------- biomes
    P = precip
    T = temp
    bio = np.zeros((H, W), np.uint8)
    medit = warm_f > 0.18
    rules = [
        (T < -7, 1),
        (T < -1, 2),
        ((T < 5) & (P < 0.28), 4),
        (T < 5, 3),
        ((T < 18) & (P < 0.20), 8),
        ((T < 21) & medit & (T > 12) & (P < 0.95), 7),
        ((T < 18) & (P < 0.42), 6),
        (T < 18, 5),
        (P < 0.22, 8),
                ((T < 23) & (P < 0.5), 9),
        (T < 23, 10),
        (P < 0.6, 9),
        (np.ones_like(T, bool), 11),
    ]
    done = np.zeros((H, W), bool)
    for cond, bid in rules:
        sel = cond & ~done & land
        bio[sel] = bid
        done |= sel
    # wetlands: flat, low, wet lowland where big rivers spread out
    slope = np.hypot(*np.gradient(ndi.gaussian_filter(elev_m, 2)))
    wetland = land & (elev_m < 200) & (slope < 6) & (acc2 > np.percentile(acc2[land], 99.2)) & (T > 0)
    wetland = ndi.binary_dilation(wetland, iterations=3) & land & (elev_m < 260) & (T > 0)
    bio[wetland] = 12
    peak = land & (elev_m > 2600) & (bio != 1)
    bio[peak] = 13
    bio[peak & (T < -2)] = 14
    bio[lake] = 15

    # ------------------------------------------------------------- render
    S = args.scale
    pal = np.array([c for _, _, c in BIOMES], float)
    BG = np.array([12, 14, 20.0])
    try:
        font = ImageFont.truetype('DejaVuSans.ttf', 13 * S)
        tfont = ImageFont.truetype('DejaVuSans-Bold.ttf', 15 * S)
    except OSError:
        font = tfont = ImageFont.load_default()

    # hillshade
    es = ndi.gaussian_filter(elev_m, 1.5)
    gy, gx = np.gradient(es)
    nx, ny, nz = -gx / 450.0, -gy / 450.0, np.ones_like(es)
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    lx, ly, lz = -0.6, -0.6, 0.55
    ll = np.sqrt(lx * lx + ly * ly + lz * lz)
    shade = (nx * lx + ny * ly + nz * lz) / (nn * ll)
    shade = shade / np.median(shade[land])

    landS = np.array(Image.fromarray((land | lake).astype(np.uint8) * 255).resize((W * S, H * S), Image.BILINEAR)) > 127
    coast = landS ^ ndi.binary_erosion(landS)

    def finish(col):
        col = np.where(inside[..., None], col, BG)
        img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((W * S, H * S), Image.BICUBIC)
        arr = np.array(img)
        arr[coast] = (arr[coast] * 0.35).astype(np.uint8)
        return Image.fromarray(arr)

    def with_legend(img, title, rows):
        leg_h = (40 + 22 * rows) * S
        out = Image.new('RGB', (W * S, H * S + leg_h), tuple(int(v) for v in BG))
        out.paste(img, (0, 0))
        d2 = ImageDraw.Draw(out)
        d2.text((20 * S, H * S + 10 * S), title, fill=(230, 230, 230), font=tfont)
        return out, d2

    # ---------------- map 1: biomes and rivers (flat colours)
    col = pal[bio]
    col = np.stack([ndi.gaussian_filter(col[..., k], 0.8) for k in range(3)], -1)
    shallow = np.array([56, 96, 142.0]); deep = np.array([34, 64, 110.0])
    oc = shallow[None, None] * (1 - depth[..., None]) + deep[None, None] * depth[..., None]
    warm_tint = np.array([40, 150, 160.0])
    wt = (warm_f * 0.45)[..., None]
    oc = oc * (1 - wt) + warm_tint * wt
    ice_f = np.clip((-lat - 72) / 8 + 0.6 * fbm(rng, (H, W), [3, 10, 25], [0.3, 0.6, 1.0]), 0, 1) ** 1.5 * 0.95
    ice_f = np.clip(ice_f, 0, 1)[..., None]
    oc = oc * (1 - ice_f) + np.array([222, 232, 240.0]) * ice_f
    col = np.where(ocean[..., None], oc, col)
    col = np.where(lake[..., None], pal[15], col)
    img = finish(col)
    draw = ImageDraw.Draw(img)

    # rivers: trace from heads downstream, smooth, draw
    thr = np.percentile(acc2[land], 98.2)
    river = land & (acc2 > thr) & (T > -6)
    river_flat = river.ravel()
    idx = np.where(river_flat)[0]
    rr = recv[idx]
    # heads = river cells with no river upstream
    up_count = np.zeros(H * W, np.int32)
    np.add.at(up_count, rr[rr >= 0], 1)
    heads = idx[up_count[idx] == 0]
    drawn = np.zeros(H * W, bool)
    amax = acc2[land].max()
    rcol = (40, 84, 168)
    polylines = []
    for h0 in sorted(heads, key=lambda i: -acc[i]):
        path = [h0]
        i = h0
        while True:
            r = recv[i]
            if r < 0:
                break
            path.append(r)
            if drawn[r] or not landflat[r]:
                break
            drawn[r] = True
            i = r
        drawn[h0] = True
        if len(path) < 6:
            continue
        pts = np.array([divmod(p, W) for p in path], float)[:, ::-1] + 0.5
        # chaikin smoothing (keep endpoints)
        for _ in range(4):
            q = pts[:-1] * 0.75 + pts[1:] * 0.25
            rpt = pts[:-1] * 0.25 + pts[1:] * 0.75
            mid = np.empty((len(q) * 2, 2)); mid[0::2] = q; mid[1::2] = rpt
            pts = np.vstack([pts[:1], mid, pts[-1:]])
        accs = np.interp(np.linspace(0, len(path) - 1, len(pts)), np.arange(len(path)), acc[path])
        polylines.append((pts, accs))
        for k in range(len(pts) - 1):
            wdt = 1.0 + 3.6 * np.sqrt(max(0.0, accs[k] - thr) / (amax - thr))
            draw.line([tuple(pts[k] * S), tuple(pts[k + 1] * S)], fill=rcol, width=max(1, int(round(wdt * S / 2))))

    present = set(np.unique(bio[land | lake]).tolist())
    shown = [b for b in BIOMES if b[0] != 0 and b[0] in present] + [(-1, 'River', rcol), (-2, 'Warm central sea', (70, 150, 165)), (-3, 'Sea ice', (222, 232, 240))]
    cols_n = 6
    out, d2 = with_legend(img, 'World of 1910: biomes and rivers', (len(shown) + cols_n - 1) // cols_n)
    for k, (_, name, c) in enumerate(shown):
        cx = 20 * S + (k % cols_n) * (W * S - 40 * S) // cols_n
        cy = H * S + 36 * S + (k // cols_n) * 22 * S
        d2.rectangle([cx, cy, cx + 16 * S, cy + 14 * S], fill=c, outline=(200, 200, 200))
        d2.text((cx + 22 * S, cy - 1 * S), name, fill=(220, 220, 220), font=font)
    save_png(out, os.path.join(args.out, 'world-1910-biomes-rivers.png'), optimize=True)

    # ---------------- map 2: elevation (hypsometric tints + hillshade)
    stops_m = [0, 200, 500, 1000, 1500, 2000, 3000, 4000, 5000]
    stops_c = np.array([(76, 134, 84), (126, 166, 96), (190, 196, 120), (214, 190, 126), (196, 156, 102),
                        (170, 122, 84), (140, 104, 92), (190, 182, 182), (250, 250, 250)], float)
    def ramp(v):
        return np.stack([np.interp(v, stops_m, stops_c[:, k]) for k in range(3)], -1)
    col = ramp(elev_m) * np.clip(shade, 0.6, 1.3)[..., None]
    sea_m = [0, 0.35, 0.7, 1.0]
    sea_c = np.array([(98, 146, 192), (70, 118, 172), (56, 100, 158), (30, 56, 104)], float)
    oc2 = np.stack([np.interp(depth, sea_m, sea_c[:, k]) for k in range(3)], -1)
    col = np.where(ocean[..., None], oc2, col)
    col = np.where(lake[..., None], np.array([110, 160, 205.0]), col)
    img = finish(col)
    out, d2 = with_legend(img, 'World of 1910: elevation', 2)
    bx0, bx1 = 20 * S, W * S - 20 * S
    by0, by1 = H * S + 38 * S, H * S + 56 * S
    nseg = len(stops_m) - 1
    for x in range(bx0, bx1):
        f = (x - bx0) / (bx1 - bx0) * nseg
        k = min(int(f), nseg - 1); t = f - k
        c = stops_c[k] * (1 - t) + stops_c[k + 1] * t
        d2.line([(x, by0), (x, by1)], fill=tuple(int(v) for v in c))
    d2.rectangle([bx0, by0, bx1, by1], outline=(200, 200, 200))
    for k, m in enumerate(stops_m):
        x = bx0 + (bx1 - bx0) * k // nseg
        d2.line([(x, by1), (x, by1 + 5 * S)], fill=(200, 200, 200), width=S)
        label = f'{m:,} m'
        tw = d2.textlength(label, font=font)
        tx = min(max(x - tw / 2, bx0), bx1 - tw)
        d2.text((tx, by1 + 7 * S), label, fill=(220, 220, 220), font=font)
    save_png(out, os.path.join(args.out, 'world-1910-elevation.png'), optimize=True)

    # data layers
    flat = pal[bio].astype(np.uint8)
    flat[~inside] = (12, 14, 20)
    flat[ocean] = pal[0]
    save_png(Image.fromarray(flat), os.path.join(args.out, 'world-1910-biomes.png'), optimize=True)
    save_png(Image.fromarray(np.clip(elev_m, 0, 65535).astype(np.uint16)), os.path.join(args.out, 'world-1910-elevation-m.png'))
    rmask = np.zeros((H, W), np.uint8)
    for pts, _ in polylines:
        for p in pts[::3]:
            rmask[min(H - 1, int(p[1])), min(W - 1, int(p[0]))] = 255
    save_png(Image.fromarray(rmask), os.path.join(args.out, 'world-1910-rivers.png'), optimize=True)
    stats = {}
    for bid, name, c in BIOMES:
        if bid in (0, 15):
            continue
        stats[name] = round(100 * float((bio[land] == bid).mean()), 1)
    meta = {
        'seed': args.seed, 'size': [W, H],
        'latitude_by_row': {'rows': LAT_Y, 'degrees': LAT_V},
        'biomes': [{'id': b, 'name': n_, 'rgb': list(c)} for b, n_, c in BIOMES],
        'land_share_percent': stats,
        'max_elevation_m': int(elev_m.max()),
        'rivers_drawn': len(polylines),
    }
    with open(os.path.join(args.out, 'world-1910-terrain.json'), 'w') as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta['land_share_percent'], indent=1), meta['max_elevation_m'], len(polylines))


if __name__ == '__main__':
    main()
