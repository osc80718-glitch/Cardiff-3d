# Progress (23 Dec 2026): half-done drafts finished, stage 2 (the Bay) finished; stopped for the client's go-ahead

**How to work:** one module at a time, no subagent swarm, no Wikimedia photo hunting (rate-limited; `refs.py` never produced a usable picture).
Most detail in the famous landmarks and city centre, simpler outer suburbs. Commit and push to `blender-cardiff` after every module. Leave `main` and `index.html` alone.
Client's main requirement: realistic, like real life. Rules and tools: BRIEF.md.

**Fresh machine setup:** Python 3.13 venv, `pip install bpy==5.3.1 pyarrow shapely mapbox_earcut scipy pillow tifffile imagecodecs`,
then `fetch_data.py`, `fetch_terrain.py`, `build_ground.py` (a few minutes; data/ is not committed). BRIEF.md names the old venv path; use the new one.

| Module | State |
|---|---|
| landmarks/castle, cathays, bay, barrage, stadium, llandaff, sophia, norwegian, stdavidshotel | DONE, each checked in a render with the real streets, houses, trees and ground around it |
| city/ground, roads, buildings, trees | DONE; whole city builds separately in 36 s, 93 s, 26 s and 25 s, peak under 2 GB each |
| shot.py | one sunlit picture (or several, `--cam`) of a small area with all layers and chosen landmarks: use this for checking |
| landmarks/station, centre (St David's, arcades, Queen Street, market), roath (lake, lighthouse, park) | NOT STARTED |
| assemble.py | sky, sun and exposure done; the FULL build (everything into cardiff.blend) has never been run |

**Next, only when the client says so:** 3 station, 4 centre, 5 roath, 6 assemble everything, fix clashes, final renders and cardiff.blend.

**Lesson:** always check a landmark with shot.py, not only preview.py. The map often has extra outlines inside a landmark (building parts, plinths) that the houses
layer turns into bungalows; list their ids in the landmark's json.

**Not surveyed / known weak points**
- Nothing has been compared with photographs. Outlines and positions are real map data; heights are recorded for about 19% of buildings, the rest are estimates.
- cathays: elevations of the Law Courts, University, Glamorgan, Bute, Temple of Peace and Registry are from general knowledge; window counts and sculpture are approximate.
- bay: shell 27 m, fly tower 37 m, Senedd roof, Pierhead tower and Ty Hywel heights are estimates; line breaks of the inscription are from memory; the Senedd wind cowl is simplified; small waterfront slabs are assumed to be seats.
- barrage: gate, gantry and lookout heights estimated; the yellow "3 Ellipses for 3 Locks" artwork and the fish pass machinery are not modelled.
- roads: parked cars, traffic, lamp spacing and most garden trees are invented to look plausible (8,900 trees and 1,500 lamps are from the map). A grass slope shows between some viaduct piers near Central station.
- ground: car-park bay markings west of the castle look random.
