# Progress (23 Dec 2026): stages 1 to 3 finished (drafts, the Bay, Central station and Central Square); stopped for the client's go-ahead

**How to work:** one module at a time, no subagent swarm, no Wikimedia photo hunting (rate-limited; `refs.py` never produced a usable picture).
Most detail in the famous landmarks and city centre, simpler outer suburbs. Commit and push to `blender-cardiff` after every module. Leave `main` and `index.html` alone.
Client's main requirement: realistic, like real life. Rules and tools: BRIEF.md.

**Fresh machine setup:** Python 3.13 venv, `pip install bpy==5.3.1 pyarrow shapely mapbox_earcut scipy pillow tifffile imagecodecs`,
then `fetch_data.py`, `fetch_terrain.py`, `build_ground.py` (a few minutes; data/ is not committed). BRIEF.md names the old venv path; use the new one.

| Module | State |
|---|---|
| landmarks/castle, cathays, bay, barrage, station (with Central Square), stadium, llandaff, sophia, norwegian, stdavidshotel | DONE, each checked in a render with the real streets, houses, trees and ground around it |
| city/ground, roads, buildings, trees | DONE; whole city builds separately in 36 s, 93 s, 26 s and 25 s, peak under 2 GB each |
| shot.py | one sunlit picture (or several, `--cam`) of a small area with all layers and chosen landmarks: use this for checking |
| landmarks/centre (St David's, arcades, Queen Street, market, St John's), roath (lake, lighthouse, park) | NOT STARTED |
| assemble.py | sky, sun and exposure done; the FULL build (everything into cardiff.blend) has never been run |

**Next, only when the client says so:** 4 centre, 5 roath, 6 assemble everything, fix clashes, final renders and cardiff.blend.

**Lesson:** always check a landmark with shot.py, not only preview.py. The map often has extra outlines inside a landmark (building parts, plinths) that the houses
layer turns into bungalows; list their ids in the landmark's json.

**Not surveyed / known weak points**
- Nothing has been compared with photographs. Outlines and positions are real map data; heights are recorded for about 19% of buildings, the rest are estimates.
- cathays: elevations of the Law Courts, University, Glamorgan, Bute, Temple of Peace and Registry are from general knowledge; window counts and sculpture are approximate.
- bay: shell 27 m, fly tower 37 m, Senedd roof, Pierhead tower and Ty Hywel heights are estimates; line breaks of the inscription are from memory; the Senedd wind cowl is simplified; small waterfront slabs are assumed to be seats.
- barrage: gate, gantry and lookout heights estimated; the yellow "3 Ellipses for 3 Locks" artwork and the fish pass machinery are not modelled.
- station: booking-hall order, lettering, canopies, tiles, lifts and water tower follow Cadw's listing text (ids 14063, 20281, 21705); heights, platform building positions, overhead line masts and trains are estimates.
  Central Square offices: outlines real, some heights real, facades are plausible designs from short written descriptions, not copies. Shop names are left off. The water tower is in its 2012 brown and cream; the later mural is not modelled.
  Betty Campbell monument is a simple silhouette, not a likeness. The planned new station building works are not shown.
- station.json has "rail_level": it holds the tracks level through the station (roads.py levels()); platforms sit 1.1 m above that line.
- roads: parked cars, traffic, lamp spacing and most garden trees are invented to look plausible (8,900 trees and 1,500 lamps are from the map).
- ground: car-park bay markings west of the castle look random.

**Reference photos:** Wikimedia thumbnails come from thumb.wikimedia.org, which this environment's network blocks; upload.wikimedia.org is allowed but rate-limits this shared address (waits of 10 minutes).
If the client allows thumb.wikimedia.org, compare every landmark with photos before the final pictures.
