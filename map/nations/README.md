# Nations (1910)

![Nations](world-1910-nations.png)

The GM's numbered nation map (`nations-numbered-source.png`) coloured and drawn over the terrain. The hatched land in the far south of the source map is shown as unclaimed.

## Named nations

| # | Name |
|---|---|
| 19 | Matterhorn |
| 20 | Koingrad |

The other 29 nations are still shown by number.

## Koingrad cities

![Koingrad](koingrad-cities.png)

`koingrad-cities.png` is a close-up of Koingrad with its capital (star), 4 major cities of about 1 million (yellow) and 7 cities of 200,000 to 800,000 (orange), placed from the GM's map `koingrad-cities-source.png`. Koingrad's railway network, traced from the GM's `koingrad-railways-source.png`, is drawn on the close-up. The same city markers appear small on the world map. City positions, types and names are in the `cities` list of `nations-config.json` (positions are on the 2000 × 1000 grid). The capital is the city of Koingrad. The other cities have no names yet: add a `name` and run the script to label them.


## Files

| File | What it is |
|---|---|
| `world-1910-nations.png` | Political map with terrain shading, rivers and labels, 4000 × 2110. Post this in Discord. |
| `world-1910-nation-ids.png` | 2000 × 1000 raster that lines up with the terrain layers. Pixel value is the nation number, 0 is sea and 255 is unclaimed. |
| `world-1910-nations.json` | Per nation: name, map colour, share of all land, how many separate pieces (islands), and land neighbours. |
| `nations-config.json` | Nation names and where each number sits on the source map. Edit names here. |
| `nations-numbered-source.png` | The GM's original numbered map. |

## Matterhorn cities

![Matterhorn](matterhorn-cities.png)

`matterhorn-cities.png` is a close-up of Matterhorn with its capital, 4 major cities and 16 cities, placed from the GM's map `matterhorn-cities-source.png`. One major city sits on a small island north of the coast that the world coastline did not have, so the island is added through `extra_islands` in `nations-config.json`. The cities have no names yet.

Matterhorn's railways were planned by `map/tools/plan_railways.py --nation 19`, not drawn by hand. Lines follow low, gentle ground inside the nation and link every mainland city. The island city has no rail link. Replace them with a hand-drawn network any time, as was done for Koingrad.

## Naming a nation or redrawing borders

1. Set `"name"` for the nation in `nations-config.json`, or replace `nations-numbered-source.png` with an updated map drawn the same way.
2. Run `python3 map/tools/render_nations.py` (needs numpy, scipy and pillow, and the terrain layers in `map/terrain`).

Small islands that were too small to carry a number go to the nation whose number sits nearest to them. Unnumbered islands far from any nation stay unclaimed.
