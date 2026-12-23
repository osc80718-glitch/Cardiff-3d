# Progress (23 Dec 2026): paused, resume in small steps to limit usage

**How to work:** one module at a time, no subagent swarm, no Wikimedia photo hunting (rate-limited; `refs.py` never produced a usable picture).
Most detail in the famous landmarks and city centre, simpler outer suburbs. Commit and push to `blender-cardiff` after every module. Leave `main` and `index.html` alone.
Client's main requirement: realistic, like real life. Rules and tools: BRIEF.md.

**Fresh machine setup:** Python 3.13 venv, `pip install bpy==5.3.1 pyarrow shapely mapbox_earcut scipy pillow tifffile imagecodecs`,
then `fetch_data.py`, `fetch_terrain.py`, `build_ground.py` (a few minutes; data/ is not committed). BRIEF.md names the old venv path; use the new one.

| Module | State |
|---|---|
| landmarks/norwegian, llandaff, stadium | draft, looks good in test renders |
| landmarks/cathays | draft; City Hall clock tower rendered; castle-style json (exclude ids) still missing; other buildings unchecked |
| landmarks/stdavidshotel | draft, rendered; black gaps along the roof edges to fix |
| landmarks/castle | DONE (288k triangles): walls, keep, moat, west range, Clock Tower, Animal Wall; checked in renders with city/ground. castle.json reserves the whole castle interior (`ground_holes_xy`) |
| landmarks/sophia | draft, never rendered |
| city/ground, roads, buildings, trees | drafts; full-area builds and speed not confirmed |
| landmarks/barrage | only barrage.json (`ground_holes_xy`: ground, roads and trees must stay out of these rings) |
| landmarks/bay, station, centre, roath | not started |
| assemble.py | look() and lighting() work; full build never run; sky renders flat grey near the horizon, make it bluer with clouds or haze |

**Order:** ~~1 castle check~~, 2 bay (next), 3 station, 4 centre, 5 barrage, 6 roath, 7 city layers, 8 assemble, fix clashes, final renders and cardiff.blend.
**Known fakery to fix:** use assemble.py's sun and sky, add surroundings, make grass and pitches less uniform.

**Found while testing (for stage 7):** city/buildings.py crashes on crop -620,300,150,900 (numpy repeat, shape (1,) vs (0,)); city/roads.py and city/trees.py have no build() yet;
city/ground.py works, but car-park bay markings west of the castle look random and woodland floor needs its trees. castle/trees: keep a few lawn trees out, they are not modelled.
