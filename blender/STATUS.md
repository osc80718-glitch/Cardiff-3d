# Progress (24 Dec 2026): all six stages finished; the whole city is joined in cardiff.blend

**How to work:** one module at a time, no subagent swarm. Photos: see the last section.
Most detail in the famous landmarks and city centre, simpler outer suburbs. Commit and push to `blender-cardiff` after every module. Leave `main` and `index.html` alone.
Client's main requirement: realistic, like real life; everything compared with real pictures, all trees in the right place. Rules and tools: BRIEF.md.

**Fresh machine setup:** Python 3.13 venv, `pip install bpy==5.3.1 pyarrow shapely mapbox_earcut scipy pillow tifffile imagecodecs rasterio pyproj zstandard`, then in this order:
`fetch_data.py`, `fetch_terrain.py`, `fetch_trees.py`, `fetch_lidar.py`, `build_survey.py`, `build_ground.py`, `build_trees.py`, `fetch_far.py` (data/ is not committed), then `assemble.py` for cardiff.blend. BRIEF.md names the old venv path; use the new one.
`fetch_lidar.py` needs `datamap.gov.wales` and `dmwproductionblob.blob.core.windows.net` allowed in the environment's network settings.

**What the model is measured from**
- Positions and outlines: OpenStreetMap contributors through Overture Maps.
- Ground, heights, roof shapes, trees: Welsh Government LiDAR 2020-2022, 1 m (Open Government Licence). Doubtful trees settled with the High Resolution Canopy Height Maps by WRI and Meta (CC BY 4.0, imagery (c) 2016 Maxar).
- Looks: photographs, by eye only.
- NOT from Google's 3D tiles on the client's page: Google's terms forbid tracing or measuring them. The client can compare by eye and report what looks wrong.

**The survey in the code**
- `survey.py` looks up ground and height at a point. `build_trees.py` finds 212,600 trees with height and crown width; only the low undergrowth in woods is invented. Species are a guess, helped by the map and `tree_species_xy`.
  Check: 92 % of the satellite map's canopy (5 m and up) lies under a listed tree, and 91 % of listed trees over 8 m also show on the satellite map (centre 89 % and 87 %, Bay 77 % and 81 %: much there was planted or built after 2016). Not fully independent, as the satellite map settled the doubtful ones.
- `impostors()` in `build_trees.py` throws out some 8,500 things the laser took for trees and the satellite does not show: new roofs, tanks, vans, masts, cranes, the big wheel at the Bay. A few may be left.
- Still water (lakes, ponds, the castle moat) stands at its surveyed level: `still()` in `city/ground.py`. Ponds lying deep in the ground get banks sloping outwards.
- `seen_green()` in `city/ground.py` lays grass wherever the satellite sees it on open ground (data/green.npz, Sentinel-2, 3 June 2023, 10 m) and the map says only school, university, works, railway, waste ground or nothing: over 110 hectares. Check before this: parks, fields and woods 84 to 99 % green on the satellite, car parks 4 %.
- `city/horizon.py` is the country out to 25 km: real heights and a Sentinel-2 photo (data/far.*, from `fetch_far.py`; contains modified Copernicus Sentinel data 2023). Beyond the city it is only a picture on the ground: no houses or trees stand there, so Penarth, Rumney and Llanishen are flat close up. `haze()` adds the blue of distance in the compositor; it runs on the processor, not a graphics card.
- `city/measured.py` gives ordinary buildings their eaves, roof slope, ridge direction, hips and stepped parts. Checked in three areas: middle error about 0, typical miss 0.4 to 0.6 m, 90 % within 1.1 to 1.9 m. 179 mapped shapes where nothing stands are left out.
- `fit.py` bends finished landmarks to surveyed heights (`refit`), swaps guessed flat roofs for surveyed levels (`restep`) or adds only the higher parts (`upper`). Rules sit at the end of each landmark's `build`.
- `check_survey.py <landmark> <out.png> [step]` compares a landmark with the survey, building by building. Trees over a roof give a false high "top". `viewpoint.py` finds camera spots with a clear view.

| Module | State |
|---|---|
| landmarks/castle, cathays, bay, barrage, station (with Central Square), stadium, llandaff, sophia, norwegian, stdavidshotel | DONE, each checked in a render with the real streets, houses, trees and ground around it |
| city/ground, roads, buildings, trees | DONE; ground, buildings and trees follow the laser survey; the buildings of the whole city take about 51 s |
| shot.py | one sunlit picture (or several, `--cam`) of a small area with all layers and chosen landmarks: use this for checking |
| landmarks/streets | DONE: 229 fronts on High Street, St Mary Street, Queen Street, the Hayes and round them get proper fronts with lit shops; six Victorian arcades are open and furnished inside; street paving |
| landmarks/centre | DONE: St John's, Old Library, Market (with its hall), St David's Hall, St David's Centre and flats, John Lewis, Central Library, Alliance, New Theatre, Tabernacle, St David's Cathedral, Capital Tower, Queens Arcade, snack bar, statues, lamps, benches |
| landmarks/roath | DONE: the valley below the dam, Scott Memorial lighthouse on its rocks, promenade with mapped planters and benches, weir and cascade, café, kiosks, viewing deck and laid-up boats, boathouse, rowing boats and pedalos, conservatory, 70 rose and flower beds, three brook bridges and the rocky weir, playground, fences, visitors, swans, geese, ducks and gulls |
| city/horizon, tanks | DONE; tanks: the round fuel tanks and silos on the docks, which are left out of buildings |
| city/roofs | DONE: planes(), the roofs of bigger pitched buildings read from the laser survey (used by buildings.py) |
| assemble.py | DONE: builds everything in about 7 minutes (5 GB of memory); a picture needs about 10.5 GB, so run nothing big beside it. 23 cameras, six of them at street level; `step_aside()` keeps people out of their way |
| squeeze.py | packs cardiff.blend (655 MB) tight enough to send, nothing removed; the .blend is not in git (GitHub refuses files over 100 MB) |

**Final pictures:** `renders/final_*.jpg`, one for each of the 23 cameras. cardiff.blend was handed over on 24 December 2026 (399 MB after squeeze.py, contents checked identical).

**Clashes found and fixed when joining:** shops on the museum's front steps (mapped as a building), the city's grass showing through the cricket field, school fields drawn as paving, dock masts drawn as trees, the museum standing 4.5 m too deep with its steps buried (its base came from the sunken yard behind; now fixed at 13.3 m), tall blocks with nearly flat roofs drawn as windowless sheds (Clayton Hotel). The fuel tanks on the docks were drawn as round flats (now city/tanks.py), and big unnamed buildings on works, dock and retail land as flats or offices (now sheds and retail units). About 1,300 bigger pitched buildings (villas, schools, vicarages) were drawn as flat-roofed boxes because their outlines were too involved for the ridge-and-gable fit: city/roofs.py now reads the roof planes out of the laser survey for some 1,170 of them (9 cm mean error), the small remainder get a plain pitched roof at the surveyed height. Market hall interior rebuilt from a photo.
**Possible next steps, only when the client says so:** law courts, university and Temple of Peace closer to photos; Central Square fronts; the 143 made-up shopfronts; house styles by area; any street the client sends photos of.

**Lesson:** always check a landmark with shot.py, not only preview.py. The map often has extra outlines inside a landmark (building parts, plinths) that the houses
layer turns into bungalows; list their ids in the landmark's json.

**Not surveyed / known weak points**
- Every landmark has been compared by eye with photographs and its heights compared with the laser survey. Most main buildings are within 1 to 2 m. Known differences left:
  museum high part 25 m against 30 surveyed (perhaps scaffolding); Hayes South flats about 5 m high in the middle; Old Library top 3 m low; Tank Tower at the castle 17 m against 23; small railway offices 2 to 3 m out;
  stadium: two 7 m wide outer strips stand at 18 to 21 m but the model's roof covers them at 33 m; some small waterfront huts 2 to 3 m out; cricket ground: some stands 1 to 4 m out; a few odd ordinary buildings, e.g. near (598,281), (631,74), (112,82).
- The survey is from 2020 to 2022: anything built or felled since then is missing or out of date. Buildings that are not on the map are missing even if the survey shows them.
- cathays: elevations of the Law Courts, University, Glamorgan, Bute, Temple of Peace and Registry are from general knowledge; window counts and sculpture are approximate.
- bay: line breaks of the inscription are from memory; the Senedd wind cowl is simplified; small waterfront slabs are assumed to be seats.
- streets: 86 fronts have their own description from a Cadw text, a photo or both (`SPEC`); the other 143 are typical Cardiff fronts picked by a hash of the building id, so they are plausible, not portraits. Most shop names are generic.
  `inner()` draws the blocks behind the street fronts that the arcades run through, so daylight reaches the arcade roofs.
- centre: the inside of St David's Centre is not modelled (only its glass roof); St David's Hall and the backs of the shopping centre are simplified.
- roath: lake, promenade, gardens and weir stand on surveyed levels (lake 20.1 m, promenade 21.8 m). Rose varieties and colours are picked at random within the mapped beds. Real blades of grass (`turf`) only on the lawns round the rose garden and conservatory; other lawns are a surface.
  Lighthouse sizes are scaled from its door in photographs; the plaque's words are only suggested by lines. The long store beside the boathouse (171efab8) is a guess: no photograph shows it. Playground equipment is typical, not a copy.
  The bowling greens, tennis courts and wild gardens come from the ordinary city layers only; their pavilions are plain buildings.
- Extra keys in a landmark's json: `water_holes_xy` (water the landmark draws itself), `ground_holes_xy` (ground it draws itself), `tree_clear_xy` (no trees), `grass_woods_xy` (grass instead of leaf litter under trees), `tree_species_xy` (kinds of tree seen in photographs).
- arcades and fronts: `corridor()` is the passage; any plot it crosses gets a named entrance automatically.
- barrage: main levels, the tall lifting frame and the control building follow the survey; the frame's shape is a guess, no photograph shows it closely; the yellow "3 Ellipses for 3 Locks" artwork and the fish pass machinery are not modelled.
- station: booking-hall order, lettering, canopies, tiles, lifts and water tower follow Cadw's listing text (ids 14063, 20281, 21705); platform building positions, overhead line masts and trains are estimates.
  Central Square offices: outlines and heights real, facades are plausible designs from short written descriptions, not copies. Shop names are left off. The water tower carries a loose impression of its painted mural, not a copy.
  Betty Campbell monument is a simple silhouette, not a likeness. The planned new station building works are not shown.
- station.json has "rail_level": it holds the tracks level through the station (roads.py levels()); platforms sit 1.1 m above that line.
- roads: parked cars, traffic and lamp spacing are invented to look plausible (1,500 lamps are from the map).
- ground: car-park bay markings west of the castle look random.

**Reference photos:** ordinary Wikimedia Commons category pages plus 960px thumbnails work if fetched slowly, one at a time, respecting the wait the site asks for. They are for looking at only: never commit them.
**Street-level pictures:** give shot.py a camera from an open spot (check it against the building outlines first); a bearing alone usually lands inside a building.
