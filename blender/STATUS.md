# Progress (23 Dec 2026): stages 1 to 4 finished (drafts, the Bay, the station, the city centre), landmarks checked against photographs; stopped for the client's go-ahead

**How to work:** one module at a time, no subagent swarm. Photos: see the last section.
Most detail in the famous landmarks and city centre, simpler outer suburbs. Commit and push to `blender-cardiff` after every module. Leave `main` and `index.html` alone.
Client's main requirement: realistic, like real life. Rules and tools: BRIEF.md.

**Fresh machine setup:** Python 3.13 venv, `pip install bpy==5.3.1 pyarrow shapely mapbox_earcut scipy pillow tifffile imagecodecs`,
then `fetch_data.py`, `fetch_terrain.py`, `build_ground.py` (a few minutes; data/ is not committed). BRIEF.md names the old venv path; use the new one.

| Module | State |
|---|---|
| landmarks/castle, cathays, bay, barrage, station (with Central Square), stadium, llandaff, sophia, norwegian, stdavidshotel | DONE, each checked in a render with the real streets, houses, trees and ground around it |
| city/ground, roads, buildings, trees | DONE; whole city builds separately in 36 s, 93 s, 26 s and 25 s, peak under 2 GB each |
| shot.py | one sunlit picture (or several, `--cam`) of a small area with all layers and chosen landmarks: use this for checking |
| landmarks/streets | DONE: 229 fronts on High Street, St Mary Street, Queen Street, the Hayes and round them get proper fronts with lit shops; six Victorian arcades are open and furnished inside; street paving |
| landmarks/centre | DONE: St John's, Old Library, Market (with its hall), St David's Hall, St David's Centre and flats, John Lewis, Central Library, Alliance, New Theatre, Tabernacle, St David's Cathedral, Capital Tower, Queens Arcade, snack bar, statues, lamps, benches |
| landmarks/roath | DONE: the valley below the dam, Scott Memorial lighthouse on its rocks, promenade with mapped planters and benches, weir and nine-step cascade, café, kiosks, viewing deck and laid-up boats, boathouse, rowing boats and pedalos, conservatory, 70 rose and flower beds, three brook bridges and the rocky weir, playground, fences, visitors, swans, geese, ducks and gulls |
| assemble.py | sky, sun and exposure done; the FULL build (everything into cardiff.blend) has never been run |

**Next, only when the client says so:** 6 assemble everything, fix clashes, final renders and cardiff.blend.

**Lesson:** always check a landmark with shot.py, not only preview.py. The map often has extra outlines inside a landmark (building parts, plinths) that the houses
layer turns into bungalows; list their ids in the landmark's json.

**Not surveyed / known weak points**
- Every landmark has been compared by eye with photographs and corrected (not measured from them). Outlines and positions are real map data; heights are recorded for about 19% of buildings, the rest are estimates.
- cathays: elevations of the Law Courts, University, Glamorgan, Bute, Temple of Peace and Registry are from general knowledge; window counts and sculpture are approximate.
- bay: shell 27 m, fly tower 37 m, Senedd roof, Pierhead tower and Ty Hywel heights are estimates; line breaks of the inscription are from memory; the Senedd wind cowl is simplified; small waterfront slabs are assumed to be seats.
- streets: 86 fronts have their own description from a Cadw text, a photo or both (`SPEC`); the other 143 are typical Cardiff fronts picked by a hash of the building id, so they are plausible, not portraits. Most shop names are generic.
  `inner()` draws the blocks behind the street fronts that the arcades run through, so daylight reaches the arcade roofs; their heights are estimates.
- centre: heights are estimates apart from Capital Tower; the inside of St David's Centre is not modelled (only its glass roof); St David's Hall and the backs of the shopping centre are simplified.
- roath: the smoothed terrain had lost the dam, so `build_ground.py` `roath()` puts the lake at 21.8 m and lowers the gardens about 3 m below the promenade (rerun `build_ground.py` on a fresh machine). The real drop is probably nearer 4 to 5 m.
  Lighthouse sizes are scaled from its door in photographs; the plaque's words are only suggested by lines. The long store beside the boathouse (171efab8) is a guess: no photograph shows it. Playground equipment is typical, not a copy.
  Trees along the west shore were added because the photographs show them and the map does not. The bowling greens, tennis courts and wild gardens come from the ordinary city layers only; their pavilions are plain buildings.
  Extra keys in roath.json: `water_holes_xy` (water the landmark draws itself), `tree_clear_xy` (no trees), `grass_woods_xy` (grass instead of leaf litter under trees).
- arcades and fronts: `corridor()` is the passage; any plot it crosses gets a named entrance automatically.
- barrage: gate, gantry and lookout heights estimated; the yellow "3 Ellipses for 3 Locks" artwork and the fish pass machinery are not modelled.
- station: booking-hall order, lettering, canopies, tiles, lifts and water tower follow Cadw's listing text (ids 14063, 20281, 21705); heights, platform building positions, overhead line masts and trains are estimates.
  Central Square offices: outlines real, some heights real, facades are plausible designs from short written descriptions, not copies. Shop names are left off. The water tower carries a loose impression of its painted mural, not a copy.
  Betty Campbell monument is a simple silhouette, not a likeness. The planned new station building works are not shown.
- station.json has "rail_level": it holds the tracks level through the station (roads.py levels()); platforms sit 1.1 m above that line.
- roads: parked cars, traffic, lamp spacing and most garden trees are invented to look plausible (8,900 trees and 1,500 lamps are from the map).
- ground: car-park bay markings west of the castle look random.

**Reference photos:** ordinary Wikimedia Commons category pages plus 960px thumbnails work if fetched slowly, one at a time, respecting the wait the site asks for. They are for looking at only: never commit them.
**Street-level pictures:** give shot.py a camera from an open spot (check it against the building outlines first); a bearing alone usually lands inside a building.
