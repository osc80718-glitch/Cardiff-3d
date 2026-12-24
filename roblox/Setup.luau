--!strict
-- Cardiff city centre: puts the imported models in the right place and adds everything that is not a model.
-- Run once in Studio (command bar or Claude), after importing the .glb files and inserting CardiffMap.rbxm:
--     require(workspace.CardiffMap.Setup)()
-- Safe to run again: it only replaces what it made itself (the folder Workspace.Cardiff and the river).
local HttpService = game:GetService("HttpService")
local STUD = 0.28 -- metres in a stud; X = east, Y = up, Z = south

local function data(name: string): any
	local pieces, i = {}, 1
	local folder = script.Parent:FindFirstChild("Data") :: Instance
	while true do
		local m = folder:FindFirstChild(name .. "_" .. i)
		if not m then break end
		table.insert(pieces, require(m :: ModuleScript) :: any)
		i += 1
	end
	assert(#pieces > 0, "CardiffMap: missing data " .. name)
	return HttpService:JSONDecode(table.concat(pieces))
end

local function try(f: () -> ()) -- some settings can only be changed inside Studio's own tools
	return (pcall(f))
end

-- where the three little marker cubes should be; every model file carries its own set
local MZ = 60 / STUD
local FAR = 700 / STUD
local TARGET = CFrame.new(0, MZ, 0)

local function rootOf(part: Instance): Instance
	local top = part
	while top.Parent and top.Parent ~= workspace and top.Parent.Name ~= "Cardiff" and top.Parent.Name ~= "Models" do
		top = top.Parent
	end
	return top
end

local function frame(o: Vector3, e: Vector3, n: Vector3): CFrame
	local x = (e - o).Unit
	local z = -(n - o).Unit
	return CFrame.fromMatrix(o, x, z:Cross(x), z)
end

local function place(model: Instance): (boolean, string)
	local mark: { [string]: BasePart } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local k = string.match(d.Name, "^MARK_[OEN]")
			if k then mark[k] = d end
		end
	end
	if not (mark.MARK_O and mark.MARK_E and mark.MARK_N) then return false, "no markers" end
	local long = (mark.MARK_E.CFrame.Position - mark.MARK_O.CFrame.Position).Magnitude
	local m = model :: Model
	if math.abs(long / FAR - 1) > 0.0005 then
		m:ScaleTo(m:GetScale() * FAR / long)
	end
	local now = frame(mark.MARK_O.CFrame.Position, mark.MARK_E.CFrame.Position, mark.MARK_N.CFrame.Position)
	m:PivotTo(TARGET * now:Inverse() * m:GetPivot())
	local off = (mark.MARK_O.CFrame.Position - TARGET.Position).Magnitude + (mark.MARK_E.CFrame.Position - Vector3.new(FAR, MZ, 0)).Magnitude + (mark.MARK_N.CFrame.Position - Vector3.new(0, MZ, -FAR)).Magnitude
	return off < 1, string.format("scale %.4f, out by %.3f studs", FAR / long, off)
end

local function part(parent: Instance, name: string, cf: CFrame, size: Vector3): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Transparency = 1
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Size = size
	p.CFrame = cf
	p.Parent = parent
	return p
end

local function folder(parent: Instance, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local Setup = {}

function Setup.models(map: Instance): { [string]: BasePart }
	-- find the imported files by their markers, line them up, and give every mesh its surface
	local look = data("look")
	local home = map:FindFirstChild("Models") or folder(map, "Models")
	local roots: { [Instance]: boolean } = {}
	for _, d in workspace:GetDescendants() do
		if d:IsA("BasePart") and string.match(d.Name, "^MARK_O") then roots[rootOf(d)] = true end
	end
	local templates: { [string]: BasePart } = {}
	local count, mended = 0, 0
	local sizes = data("sizes")
	local seen: { [string]: boolean } = {}
	-- which file is each of them? the one that shares most names; a fresh import takes the place of the copy from last time
	local files: { [string]: Instance } = {}
	for root in roots do
		local file, best = "", 0
		for f, list in sizes do
			local n = 0
			for _, d in root:GetDescendants() do
				if d:IsA("BasePart") and list[d.Name] and string.sub(d.Name, 1, 5) ~= "MARK_" then n += 1 end
			end
			if n > best then file, best = f, n end
		end
		local other = files[file]
		if other then
			local mine, theirs = root.Parent == home, other.Parent == home
			assert(mine ~= theirs, "CardiffMap: " .. file .. " was imported twice: delete one of the two copies and run this again")
			print("CardiffMap:", file, "- the new import replaces the old one")
			if mine then root:Destroy() else other:Destroy(); files[file] = root end
		else
			files[file] = root
		end
	end
	for file, root in files do
		local ok, why = place(root)
		-- the markers carry a code that changes whenever the file does
		local fresh = false
		for _, d in root:GetDescendants() do
			if string.match(d.Name, "^MARK_O") and (sizes[file] or {})[d.Name] then fresh = true end
		end
		if not fresh then
			warn("CardiffMap:", file, "is an old copy: import the new file and run this again")
			root.Parent = home
			continue
		end
		seen[file] = true
		print("CardiffMap:", file, if ok then "lined up" else "NOT LINED UP", why)
		root.Parent = home
		local found = 0
		for _, d in root:GetDescendants() do
			local z = if d:IsA("BasePart") then (sizes[file] or {})[d.Name] else nil
			if z then
				found += 1
				local size, at = Vector3.new(z[1], z[2], z[3]), Vector3.new(z[4], z[5], z[6])
				if (d.Size - size).Magnitude > 0.05 or (d.CFrame.Position - at).Magnitude > 0.05 then
					mended += 1
					d.Size = size
					d.CFrame = CFrame.new(at) * d.CFrame.Rotation
				end
			end
		end
		local all = 0
		for _ in sizes[file] or {} do all += 1 end
		if found < all then warn("CardiffMap:", file, "has only", found, "of its", all, "meshes: import it again") end
		for _, d in root:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide = false
				d.CanTouch = false
				d.CanQuery = false
				if string.sub(d.Name, 1, 5) == "MARK_" then
					d.Transparency = 1
					d.CastShadow = false
				elseif string.sub(d.Name, 1, 2) == "T_" then
					templates[d.Name] = d
				else
					count += 1
					local key = string.match(d.Name, "^(.-)__") or d.Name
					local l = look[key]
					if l then
						d.Material = (Enum.Material :: any)[l[1]]
						d.Color = Color3.fromRGB(l[2], l[3], l[4])
						if key == "water" then d.Reflectance = 0.15 end
						if string.match(key, "^s_glass") then d.Reflectance = 0.12 end
						if key == "s_shopglass" then d.Transparency = 0.6; d.Reflectance = 0.08; d.CastShadow = false end
						if string.match(key, "^s_lamp") then d.CastShadow = false end
					end
					local ground = l and not string.match(key, "^[wrfpls]_")
					if ground then d.CastShadow = false end
				end
				if d:IsA("MeshPart") then
					try(function() (d :: any).CollisionFidelity = Enum.CollisionFidelity.Box end)
					-- roofs, thin sheets and railings are seen from both sides
					if string.match(d.Name, "^[rlp]_") or string.match(d.Name, "^s_shopglass") then try(function() (d :: any).DoubleSided = true end) end
					try(function() (d :: any).RenderFidelity = if string.match(d.Name, "^[Tls]_") then Enum.RenderFidelity.Automatic else Enum.RenderFidelity.Precise end)
				end
			end
		end
	end
	for f in sizes do
		if not seen[f] then warn("CardiffMap:", f, "has not been imported yet") end
	end
	print("CardiffMap: meshes", count, "put right after import", mended)
	return templates
end

function Setup.floor(map: Instance)
	-- invisible slabs that cars and people stand on, lying exactly under the drawn streets
	local f = folder(map, "Floor")
	local d = data("floor")
	for i = 1, #d, 6 do
		local gx, gy, c = d[i + 3], d[i + 4], d[i + 5]
		local right = Vector3.new(1, gx, 0).Unit
		local up = Vector3.new(-gx, 1, gy).Unit -- north is -Z, so a slope up to the north leans back to +Z
		local cf = CFrame.fromMatrix(Vector3.new(d[i], d[i + 1], d[i + 2]), right, up, right:Cross(up))
		local p = part(f, "Slab", cf * CFrame.new(0, -1.5, 0), Vector3.new(c * math.sqrt(1 + gx * gx) + 0.1, 3, c * math.sqrt(1 + gy * gy) + 0.1))
		p.Material = Enum.Material.Asphalt
	end
	d = data("deck")
	for i = 1, #d, 7 do
		local a, b = Vector3.new(d[i], d[i + 1], d[i + 2]), Vector3.new(d[i + 3], d[i + 4], d[i + 5])
		local p = part(f, "Bridge", CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, -0.5, 0), Vector3.new(d[i + 6], 1, (b - a).Magnitude + 0.4))
		p.Material = Enum.Material.Asphalt
	end
end

function Setup.walls(map: Instance)
	-- invisible walls round the blocks of buildings, along railway banks and bridge sides, and along the edge of the map
	local f = folder(map, "Walls")
	local d = data("walls")
	for i = 1, #d, 6 do
		local high = d[i + 5]
		local a, b = Vector3.new(d[i], d[i + 4], d[i + 1]), Vector3.new(d[i + 2], d[i + 4], d[i + 3])
		part(f, "Wall", CFrame.lookAt((a + b) / 2, b) * CFrame.new(0, high / 2, 0), Vector3.new(1, high, (b - a).Magnitude + 0.5))
	end
	local x0, x1, z0, z1 = -800 / STUD, 800 / STUD, -1200 / STUD, 400 / STUD
	for _, e in { { x0, (z0 + z1) / 2, 4, z1 - z0 }, { x1, (z0 + z1) / 2, 4, z1 - z0 }, { (x0 + x1) / 2, z0, x1 - x0, 4 }, { (x0 + x1) / 2, z1, x1 - x0, 4 } } do
		-- a part can be at most 2048 studs long
		local along = e[3] > e[4]
		for k = 0, 2 do
			local L = math.max(e[3], e[4]) / 3
			local s = (k - 1) * L
			part(f, "Edge", CFrame.new(e[1] + (if along then s else 0), 100, e[2] + (if along then 0 else s)), Vector3.new(if along then L else 4, 300, if along then 4 else L))
		end
	end
end

function Setup.river()
	-- the Taff as real Roblox water with a muddy bed
	local terrain = workspace.Terrain
	local d = data("river")
	for i = 1, #d, 4 do
		local xa, xb, z, y = d[i], d[i + 1], d[i + 2], d[i + 3]
		local at = Vector3.new((xa + xb) / 2, 0, z)
		terrain:FillBlock(CFrame.new(at.X, y - 10, at.Z), Vector3.new(xb - xa, 4, 4), Enum.Material.Mud)
		terrain:FillBlock(CFrame.new(at.X, y - 4, at.Z), Vector3.new(xb - xa, 8, 4), Enum.Material.Water)
	end
	terrain.WaterColor = Color3.fromRGB(74, 88, 78)
	terrain.WaterTransparency = 0.25
	terrain.WaterReflectance = 0.6
	terrain.WaterWaveSize = 0.08
	terrain.WaterWaveSpeed = 6
end

function Setup.plants(map: Instance, templates: { [string]: BasePart })
	-- trees, bushes, hedges, lamps and traffic lights: copies of one model each
	local f = folder(map, "Plants and lamps")
	local meta, d = data("templates"), data("plants")
	local extra = { T_signal = { "T_signal_red", "T_signal_amber", "T_signal_green" }, T_beacon = { "T_beacon_globe" } }
	for name, list in d do
		local group = folder(f, string.sub(name, 3))
		local parts = { name }
		for _, e in extra[name] or {} do table.insert(parts, e) end
		for _, pn in parts do
			local t, m = templates[pn], meta[pn]
			if t and m then
				local turn = t.CFrame.Rotation
				for i = 1, #list, 6 do
					local sw, sh = list[i + 3], list[i + 4]
					local wide = if name == "T_hedge" then 1 else sw
					local c = t:Clone()
					c.Name = pn
					c.Size = Vector3.new(m[1] * sw, m[2] * sh, m[3] * wide)
					c.CFrame = CFrame.new(list[i], list[i + 1], list[i + 2]) * CFrame.Angles(0, list[i + 5], 0) * CFrame.new(m[4] * sw, m[5] * sh, m[6] * wide) * turn
					c.Parent = group
				end
			else
				warn("CardiffMap: no model for", pn)
			end
		end
	end
	for _, t in templates do t.Transparency = 1; t.CastShadow = false end
end

function Setup.starts(map: Instance)
	-- places for cars to appear: on Castle Street, facing the way the traffic goes
	local f = folder(map, "StartPoints")
	local d = data("starts")
	for i = 1, #d, 4 do
		local p = part(f, "Start" .. (i + 3) // 4, CFrame.new(d[i], d[i + 1] + 3, d[i + 2]) * CFrame.Angles(0, d[i + 3], 0), Vector3.new(6, 1, 12))
		p.CanCollide = false
		p.CanQuery = false
	end
end

function Setup.run()
	local old = workspace:FindFirstChild("Cardiff")
	local map = old or folder(workspace, "Cardiff")
	for _, n in { "Floor", "Walls", "Plants and lamps", "StartPoints" } do
		local o = map:FindFirstChild(n)
		if o then o:Destroy() end
	end
	local templates = Setup.models(map)
	Setup.floor(map)
	Setup.walls(map)
	Setup.river()
	Setup.plants(map, templates)
	Setup.starts(map)
	print("CardiffMap: done. Start points are in Workspace.Cardiff.StartPoints")
	return map
end

return setmetatable(Setup, { __call = Setup.run }) :: any
