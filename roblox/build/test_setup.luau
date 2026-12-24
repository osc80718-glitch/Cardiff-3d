-- Runs Setup.luau outside Studio (with lune): pretends each .glb was imported turned round and at the wrong size, then checks every position.
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local luau = require("@lune/luau")
local process = require("@lune/process")
local dir = process.args[1]
local Vector3, CFrame, Color3, Instance, Enum = roblox.Vector3, roblox.CFrame, roblox.Color3, roblox.Instance, roblox.Enum
local model = roblox.deserializeModel(fs.readFile(dir .. "/CardiffMap.rbxm"))
local game = Instance.new("DataModel")
local workspace = game:GetService("Workspace")
local map = model[1]
map.Parent = workspace
print("package:", map.Name, #map:GetDescendants(), "items")
-- the few engine functions the script uses, written out
local function each(m, f) for _, d in m:GetDescendants() do if d:IsA("BasePart") then f(d) end end end
local scales, fills = {}, { n = 0, water = 0 }
roblox.implementMethod("Model", "GetScale", function(m) return scales[m.Name] or 1 end)
roblox.implementMethod("Model", "ScaleTo", function(m, s) local k = s / (scales[m.Name] or 1); scales[m.Name] = s; each(m, function(p) p.Size *= k; p.CFrame = CFrame.new(p.CFrame.Position * k) * p.CFrame.Rotation end) end)
roblox.implementMethod("Model", "GetPivot", function(m) return CFrame.new() end)
roblox.implementMethod("Model", "PivotTo", function(m, cf) each(m, function(p) p.CFrame = cf * p.CFrame end) end)
roblox.implementMethod("Terrain", "FillBlock", function(_, cf, size, material) fills.n += 1; if material == Enum.Material.Water then fills.water += size.X * size.Z end; assert(size.X > 0) end)
local want, total, hurt = {}, 0, 0
for _, f in fs.readDir(dir) do
	if string.sub(f, -4) ~= ".glb" then continue end
	local raw = fs.readFile(dir .. "/" .. f)
	local len = string.unpack("<I4", raw, 13)
	local g = serde.decode("json", string.sub(raw, 21, 20 + len))
	local m = Instance.new("Model")
	m.Name = f
	local k = 0.5 + #f / 20
	local wrong = CFrame.new(300, 50, -900) * CFrame.Angles(0, 1.1 + #f, 0)
	for _, n in g.nodes do
		local a = g.accessors[g.meshes[n.mesh + 1].primitives[1].attributes.POSITION + 1]
		local p = Instance.new("MeshPart")
		p.Name = n.name
		local mid = Vector3.new(n.translation[1] + (a.min[1] + a.max[1]) / 2, n.translation[2] + (a.min[2] + a.max[2]) / 2, n.translation[3] + (a.min[3] + a.max[3]) / 2)
		p.Size = Vector3.new(a.max[1] - a.min[1], a.max[2] - a.min[2], a.max[3] - a.min[3]) * k
		p.CFrame = CFrame.new((wrong * CFrame.new(mid * k)).Position) * wrong.Rotation
		if total % 50 == 7 and string.sub(n.name, 1, 5) ~= "MARK_" then p.Size = Vector3.new(math.min(p.Size.X, 300), p.Size.Y, math.min(p.Size.Z, 300)); p.CFrame += Vector3.new(3, 0, 0); hurt += 1 end -- as if squashed by the importer
		p.Parent = m
		want[f .. "/" .. n.name] = { mid, p, Vector3.new(math.max(a.max[1] - a.min[1], 0.001), math.max(a.max[2] - a.min[2], 0.001), math.max(a.max[3] - a.min[3], 0.001)) }
		total += 1
		assert(math.max(p.Size.X, p.Size.Y, p.Size.Z) / k <= 2048, n.name .. " is too large")
		assert(g.accessors[g.meshes[n.mesh + 1].primitives[1].indices + 1].count <= 60000, n.name .. " has too many triangles")
	end
	m.Parent = workspace
end
local jsonService = { JSONDecode = function(_, s) return serde.decode("json", s) end }
local expected, warned = false, 0
local env = { script = map.Setup, workspace = workspace, game = { GetService = function(_, n) return if n == "HttpService" then jsonService else game:GetService(n) end }, Vector3 = Vector3, CFrame = CFrame, Color3 = Color3, Instance = Instance, Enum = Enum, warn = function(...) print("WARN", ...); if expected then warned += 1 else error("warning") end end }
env.require = function(m) return luau.load(m.Source, { debugName = m.Name })() end
local Setup = luau.load(map.Setup.Source, { debugName = "Setup", environment = env, injectGlobals = true })()
local made = Setup()
local worst, name = 0, ""
for n, w in want do
	local off = (w[2].CFrame.Position - w[1]).Magnitude
	if off > worst then worst, name = off, n end
	assert((w[2].Size - w[3]).Magnitude < 0.06, n .. " has the wrong size")
end
print("squashed on purpose", hurt)
print("models:", total, "worst position error", string.format("%.4f studs", worst), name)
assert(worst < 0.1, "models are not in the right place")
local c = {}
for _, f in made:GetChildren() do c[f.Name] = #f:GetDescendants() end
print("made:", serde.encode("json", c), "river calls", fills.n, "water m2", math.floor(fills.water * 0.28 * 0.28))
fs.writeFile(process.args[2], serde.encode("json", (function() local o = {}; for _, p in made.Floor:GetChildren() do local q = p.CFrame * CFrame.new(0, p.Size.Y / 2, 0); table.insert(o, { q.X, q.Y, q.Z, q.UpVector.X, q.UpVector.Y, q.UpVector.Z, p.Size.X, p.Size.Z, if p.Name == "Slab" then 0 else 1 }) end; return o end)()))
fs.writeFile(process.args[2] .. ".walls", serde.encode("json", (function() local o = {}; for _, p in made.Walls:GetChildren() do if p.Name == "Wall" then local q, s = p.CFrame, p.Size / 2; local a, b = q * Vector3.new(0, 0, -s.Z), q * Vector3.new(0, 0, s.Z); table.insert(o, { a.X, a.Z, b.X, b.Z, q.Y - s.Y, q.Y + s.Y }) end end; return o end)()))
local look = made.StartPoints.Start1.CFrame.LookVector
print("first start point", made.StartPoints.Start1.CFrame.Position, "looks", look)
Setup() -- a second run must not double anything
local again = {}
for _, f in made:GetChildren() do again[f.Name] = #f:GetDescendants() end
for k, v in c do assert(again[k] == v, k .. " changed on the second run: " .. v .. " -> " .. tostring(again[k])) end
print("second run gives the same result")
-- importing a file again: the new copy takes the old one's place and lands exactly there
local home = made.Models
local before = #home:GetChildren()
local first = home:FindFirstChild("7_castle_street.glb")
local copy = first:Clone()
each(copy, function(p) p.Size *= 1.7; p.CFrame = CFrame.new(50, 9, 70) * CFrame.Angles(0, 0.8, 0) * CFrame.new(p.CFrame.Position * 1.7) end)
scales[copy.Name] = 1
copy.Parent = workspace
Setup()
assert(#home:GetChildren() == before and first.Parent == nil and copy.Parent == home, "the new import did not replace the old one")
local far, seen7 = 0, 0
for _, d in copy:GetDescendants() do local w = want["7_castle_street.glb/" .. d.Name]; if w and string.sub(d.Name, 1, 5) ~= "MARK_" then seen7 += 1; far = math.max(far, (d.CFrame.Position - w[1]).Magnitude); assert((d.Size - w[3]).Magnitude < 0.06) end end
assert(seen7 > 20 and far < 0.1, "the new copy is in the wrong place")
print("import again: replaced,", seen7, "pieces, worst error", string.format("%.4f", far))
-- an old copy of a file is left alone and reported
for _, d in copy:GetDescendants() do if string.sub(d.Name, 1, 5) == "MARK_" then d.Name = string.sub(d.Name, 1, 6) end end
local size0 = copy:FindFirstChildWhichIsA("MeshPart", true).Size
expected = true
Setup()
assert(warned == 2, "an old copy must be reported") -- once as old, once as still missing
assert(copy:FindFirstChildWhichIsA("MeshPart", true).Size == size0)
print("old copy: left alone")
