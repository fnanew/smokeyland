"""Plan a railway network for a nation from its cities and the terrain.

Rails take the cheapest path over land inside the nation, where steep ground
costs more, so lines follow valleys and coasts. The network is a minimum
spanning tree over the cities plus extra links that give big shortcuts.
Island cities with no land route are left off.

    python3 map/tools/plan_railways.py --nation 19

The lines are written to map/nations/nations-config.json under
regional_maps[...].rail_lines (world 2000 grid), then render_nations.py draws them.
"""
import argparse, json, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.graph import MCP_Geometric

ROOT = os.path.join(os.path.dirname(__file__), '..')
CFG = os.path.join(ROOT, 'nations', 'nations-config.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nation', type=int, required=True)
    ap.add_argument('--zoom', type=int, default=4, help='planning grid per world pixel')
    args = ap.parse_args()
    cfg = json.load(open(CFG))
    k = args.nation
    ids = np.array(Image.open(os.path.join(ROOT, 'nations', 'world-1910-nation-ids.png')))
    elev = np.array(Image.open(os.path.join(ROOT, 'terrain', 'world-1910-elevation-m.png'))).astype(float)
    cities = [c for c in cfg['cities'] if c['nation'] == k]
    reg = next(r for r in cfg['regional_maps'] if r['nation'] == k)
    x0, y0, x1, y1 = reg['box_world_2000']
    Z = args.zoom
    sub_ids = ids[y0:y1, x0:x1]
    sub_e = elev[y0:y1, x0:x1]
    up = lambda a, m: np.array(Image.fromarray(a).resize(((x1 - x0) * Z, (y1 - y0) * Z), m))
    mine = up((sub_ids == k).astype(np.uint8) * 255, Image.BILINEAR) > 127
    e = ndi.gaussian_filter(up(sub_e.astype(np.float32), Image.BICUBIC), 2)
    slope = np.hypot(*np.gradient(e))
    cost = 1 + (slope / 8.0) ** 2 + e / 1500.0
    # keep away from the coast a little; outside the nation is very costly
    inner = ndi.distance_transform_edt(mine)
    cost += 3 * np.exp(-inner / 2.0)
    cost[~mine] = 400

    pts = [((c['xy_world_2000'][1] - y0) * Z, (c['xy_world_2000'][0] - x0) * Z) for c in cities]
    pts = [(int(round(y)), int(round(x))) for y, x in pts]
    # snap coastal cities onto the nation's land
    _, (iy, ix) = ndi.distance_transform_edt(~mine, return_indices=True)
    far = ndi.distance_transform_edt(~mine)
    lab, _ = ndi.label(mine)
    reach = []
    for i, (y, x) in enumerate(pts):
        if far[y, x] > 3 * Z:
            reach.append(0)  # out at sea (an island the coastline lacks)
            continue
        pts[i] = (int(iy[y, x]), int(ix[y, x]))
        reach.append(lab[pts[i]])
    main_lab = np.bincount([r for r in reach if r]).argmax()
    nodes = [i for i in range(len(pts)) if reach[i] == main_lab]
    skipped = [i for i in range(len(pts)) if i not in nodes]

    n = len(nodes)
    D = np.full((n, n), np.inf)
    paths = {}
    for a in range(n):
        m = MCP_Geometric(cost)
        cum, _ = m.find_costs([pts[nodes[a]]])
        for b in range(n):
            if a != b:
                D[a, b] = cum[pts[nodes[b]]]
                if a < b:
                    paths[(a, b)] = m.traceback(pts[nodes[b]])
    # minimum spanning tree (Prim)
    inT = {0}; edges = []
    while len(inT) < n:
        best = min(((D[i, j], i, j) for i in inT for j in range(n) if j not in inT))
        edges.append((best[1], best[2])); inT.add(best[2])

    def graph_dist(E):
        G = np.full((n, n), np.inf); np.fill_diagonal(G, 0)
        for i, j in E:
            G[i, j] = G[j, i] = D[i, j]
        for m_ in range(n):
            G = np.minimum(G, G[:, m_:m_ + 1] + G[m_:m_ + 1, :])
        return G
    # add shortcut links where the network detour is much longer than a direct line
    for _ in range(n):
        G = graph_dist(edges)
        ratio = [(G[i, j] / D[i, j], i, j) for i in range(n) for j in range(i + 1, n)
                 if (i, j) not in edges and (j, i) not in edges and D[i, j] < np.median(D[np.isfinite(D)])]
        if not ratio:
            break
        r, i, j = max(ratio)
        if r < 1.8:
            break
        edges.append((i, j))

    lines = []
    for i, j in edges:
        a, b = min(i, j), max(i, j)
        p = np.array(paths[(a, b)], float)
        p = p[::3] if len(p) > 6 else p
        for _ in range(3):
            q = p[:-1] * 0.75 + p[1:] * 0.25; r_ = p[:-1] * 0.25 + p[1:] * 0.75
            mid = np.empty((len(q) * 2, 2)); mid[0::2] = q; mid[1::2] = r_
            p = np.vstack([p[:1], mid, p[-1:]])
        lines.append([[round(x0 + x / Z, 2), round(y0 + y / Z, 2)] for y, x in p[::2].tolist() + [p[-1].tolist()]])
    reg['rail_lines'] = lines
    reg['rail_note'] = 'Planned by map/tools/plan_railways.py'
    json.dump(cfg, open(CFG, 'w'), indent=1)
    print(len(lines), 'lines;', 'not connected by land:', [cities[i]['type'] + str(cities[i]['xy_world_2000']) for i in skipped])


if __name__ == '__main__':
    main()
