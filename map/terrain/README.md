# World terrain (1910)

Generated terrain, climate, biomes and rivers drawn on the coastline of `map/world-1894.webp`. Nations and borders are not drawn yet.

![Biomes and rivers](world-1910-biomes-rivers.png)

![Elevation](world-1910-elevation.png)

## Files

| File | What it is |
|---|---|
| `world-1910-biomes-rivers.png` | Biome and river map with legend, 4000 × 2212. Post this in Discord. |
| `world-1910-elevation.png` | Shaded elevation map with a metres scale, 4000 × 2168. Post this in Discord. |
| `world-1910-biomes.png` | Flat biome colours at 2000 × 1000, one colour per biome (see the JSON for the colour key). Useful for "what terrain is at this pixel" lookups. |
| `world-1910-elevation-m.png` | 16-bit greyscale, each pixel is elevation in metres. Sea is 0. |
| `world-1910-rivers.png` | River mask, white where a major river runs. |
| `world-1910-terrain.json` | Seed, biome colour key, share of land in each biome, latitude per row. |

## How the world works

- **Latitude.** The equator runs through the northern continent. The central sea sits at about 35 to 40°S and the far south is polar. Rows map to latitude as listed in the JSON.
- **Warm central sea.** The sea between the three continents is warm like the Mediterranean. Its coasts are a little warmer and wetter, and carry Mediterranean scrub.
- **Cold south.** The southern continent is mostly ice sheet, with tundra and taiga along its northern coast. Sea ice forms around it.
- **Rain.** Trade winds blow from the east near the equator and westerlies from the west at mid-latitudes. Rain falls on windward coasts and mountains, and leeward sides are drier.
- **Rivers** follow the elevation down to the sea, and get wider as they collect more rain.

## Regenerating

```
pip install numpy scipy pillow
python3 map/tools/generate_terrain.py --src map/world-1894.webp --out map/terrain --seed 1910
```

Change `--seed` for a different landscape on the same coastline. The climate settings are at the top of the script.
