# Map archive

Every earlier version of every rendered map image, kept instead of deleted. Files are named `<map name>--<UTC date>-<time>.png`, where the time is when that version was made.

The render scripts (`map/tools/generate_terrain.py`, `render_nations.py`) archive the old image here automatically before writing a new one. The current version of each map stays in `map/terrain` or `map/nations`.
