# Cardiff city centre for Roblox

The middle of Cardiff at real size (1 stud = 0.28 m), from Central station up to City Hall and the museum, and from the west bank of the Taff to past St David's: 1.6 km × 1.6 km (5,714 × 5,714 studs), 83 km of streets and lanes.

## What is in `map/`

| File | What it is |
|---|---|
| `1_ground.glb` | roads, pavements, kerbs, road markings, grass, bridges, railway |
| `2_buildings.glb` | every ordinary building, with its surveyed height and roof |
| `3_street_fronts.glb` | the shopping streets' fronts, pictured from the detailed Blender model |
| `4_landmarks.glb` | castle, stadium, Central station, City Hall, museum, St John's and more |
| `5_trees_and_lamps.glb` | one model of each kind of tree, lamp and traffic light |
| `6_beyond_the_edge.glb` | plain blocks and land beyond the edge, only to look at |
| `7_castle_street.glb` | Castle Street in full 3D, from the river bridge to High Street and a little way along Duke Street: real window frames, ledges, doorways, shop interiors, sharp stone and brick |
| `CardiffMap.rbxm` | the set-up script and its data: driving surface, walls, river, trees, start points |

## Putting it into Studio

1. Save a copy of the game first (File > Save to File As).
2. Import the seven `.glb` files with **File > Import 3D** (Studio's importer; several can be chosen at once). Leave the settings as they are (**Upload To Roblox** and **Import Only As A Model** both on; if there is a **Scale Unit**, choose Stud). Position, turn and size do not matter: each file carries three small marker cubes and the script lines everything up from them.
3. Right-click **Workspace > Insert > Insert from File** and choose `CardiffMap.rbxm`.
4. In the command bar (View > Command Bar), run:

   ```lua
   require(workspace.CardiffMap.Setup)()
   ```

   It should print `lined up` seven times and then `done`; it says so if a file is missing, is an old copy or was imported twice. It can be run again safely: it only replaces what it made itself.
5. Delete the old Baseplate. `Workspace.CardiffMap` can be moved to ServerStorage afterwards.

### Updating a map that is already in the game

Delete the old `CardiffMap` from Workspace (not `Cardiff`), import only the files that changed, insert the new `CardiffMap.rbxm` and run the same line again. Each new file takes the place of its old copy by itself. If a file still needs importing, the script names it.

Changed when Castle Street was added: `2_buildings.glb`, `3_street_fronts.glb`, `5_trees_and_lamps.glb`, `7_castle_street.glb` (new) and `CardiffMap.rbxm`.

Everything lands in `Workspace.Cardiff`:

- `Models`: what you see. Nothing here can be bumped into.
- `Floor` and `Walls`: invisible parts that cars and people stand on or bump into.
- `Plants and lamps`: copies of the tree and lamp models.
- `StartPoints`: 24 invisible parts on the streets by the castle; each faces the way the traffic goes (its front). Put new cars there.

## Good settings

- `Workspace.StreamingEnabled`: off to begin with, so the whole centre is always visible. If a slow computer struggles, turn it on with `StreamingTargetRadius` 4000 and `StreamingMinRadius` 1000.
- Lighting: `ClockTime` 14, `GeographicLatitude` 51.5, an `Atmosphere` with Density 0.25 and a light blue-grey colour.
- Traffic drives on the **left**.

## How it was made

`build/` holds the scripts (Python with Blender 5 as a module), run in this order: `outline.py`, `ground.py`, `floor.py`, `shells.py`, `photo.py`/`fronts.py`, `walls.py`, `shopfronts.py`, `atlas.py`, `shells.py` again, `landmarks.py`, `plants.py`, `trees_light.py`, `ring.py`, `pack.py`, then for Castle Street `street3d_take.py`, `street3d_fronts.py`, `street3d_hotels.py`, `street3d.py`, then `pack.py look`, `data.py`, `package.py`. Checks: `test_setup.luau` runs the set-up script outside Studio on files imported askew; `check_floor.py` compares the invisible floor with the drawn ground; `check_drive.py` drives the middle of every street looking for holes, steps and walls in the way.

Castle Street from the bridge to High Street was modelled by eye from photographs on Wikimedia Commons and geograph and from Cadw's listed building descriptions; no photograph is included. The backs, the insides of the shops, the three small houses by Womanby Street and the fronts on Duke Street are partly guesswork. Shop names on ordinary streets are made up. Trees stand where the canopy map shows them.

## Credits (keep these in the game's description)

© OpenStreetMap contributors, via the Overture Maps Foundation (ODbL). Contains Welsh Government LiDAR data and other public sector information licensed under the Open Government Licence v3.0. Tree heights: World Resources Institute and Meta, CC BY 4.0. Contains modified Copernicus Sentinel data 2023. Terrain Tiles on AWS (Mapzen and its sources).
