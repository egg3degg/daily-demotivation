extends "res://kit/kit.gd"
# godot_10_soft: godot_10_physics_willpower rebuilt with the reusable soft look (look/soft_*.gd):
# soft PCSS key shadow, SSAO contact darkening, filmic tonemap, matte clay/wood, satin marbles,
# low emission. Same joke, text, marble paths and timing as the original.
# Event log for the soft foley mix: -- --events=/path/events.txt
# godot_10_physics_willpower: Demotivational Physics Simulation #2 — "MY MOTIVATION TONIGHT"
# 10.0s (300 frames @ 30fps). Tactile 3D Pachinko / Plinko funnel board in warm studio clay/acrylic.
# 12 golden "Motivation" marbles bounce off metallic pegs; tiny angled pins deflect every marble
# away from GYM / SIDE PROJECT / SLEEP 10PM into the huge glowing neon-magenta "47 REELS IN BED" bucket.
# Last marble pauses 0.45s on the rim of GYM, then tips straight into 47 REELS IN BED -> "Gravity wins again."

const TOTAL := 10.0
const FPS := 30.0
const R_MARBLE := 0.125
const R_PEG := 0.072

var frame := 0
var pegs: Array = []          # [{pos: Vector3, node: MeshInstance3D, ring: MeshInstance3D, ring_mat: StandardMaterial3D}]
var marbles: Array = []       # [{node, mat, shadow, path: Array, rim_pause: Dictionary, land_t: float, land_pos: Vector3}]
var peg_hit_times: Dictionary = {} # peg_idx -> Array of hit times
var reels_bucket_mat: StandardMaterial3D
var reels_light: OmniLight3D

# 2D HUD
var bucket_panels: Array = [] # 4 bottom bucket HUD tags + live counters
var reels_count_lbl: Label
var end_card: Panel
var head_lbl: Label
var gym_pin: MeshInstance3D
var events_path := ""
var soft_rig: Dictionary = {}
var blob_tex: Texture2D
var peg_shadow_mat: StandardMaterial3D
var marble_shadow_mat: StandardMaterial3D
const SHADOW_OFF := Vector2(0.075, -0.085) # cast down-right, away from the upper-left key

# Board peg layout: 6 staggered rows (y from 3.45 down to 0.70)
const PEG_ROWS := [
	{"y": 3.40, "xs": [-1.20, -0.40, 0.40, 1.20]},
	{"y": 2.86, "xs": [-1.60, -0.80, 0.00, 0.80, 1.60]},
	{"y": 2.32, "xs": [-1.20, -0.40, 0.40, 1.20]},
	{"y": 1.78, "xs": [-1.60, -0.80, 0.00, 0.80, 1.60]},
	{"y": 1.24, "xs": [-1.20, -0.40, 0.40, 1.20]},
	{"y": 0.70, "xs": [-1.52, -0.82, -0.14, 0.64, 1.44]},
]

func _ready() -> void:
	load_kit_fonts()
	for a in OS.get_cmdline_user_args():
		if a.trim_prefix("--").begins_with("events="):
			events_path = a.trim_prefix("--").substr(7)
	var fwd := RenderingServer.get_current_rendering_method() != "gl_compatibility"
	env = SoftEnvironment.attach(self, "forward" if fwd else "compat")
	env.background_color = Color(0.86, 0.81, 0.74)
	env.ambient_light_color = Color(0.90, 0.86, 0.80)
	env.ambient_light_energy = 0.42
	env.ssao_radius = 0.22
	env.ssao_intensity = 2.6
	soft_rig = SoftLighting.build(self, fwd)
	lights = soft_rig
	var key: DirectionalLight3D = soft_rig["key"]
	key.rotation_degrees = Vector3(-42, -32, 0)
	key.light_color = Color(1.0, 0.95, 0.87)
	key.light_energy = 1.25
	key.shadow_opacity = 0.85
	if fwd:
		key.light_angular_distance = 3.0
	var fill: DirectionalLight3D = soft_rig["fill"]
	fill.rotation_degrees = Vector3(-18, 150, 0)
	fill.light_color = Color(0.80, 0.86, 1.0)
	fill.light_energy = 0.38
	# The ring bounce lights belong to the godot_09 arena; not used on the Plinko board.
	for o in soft_rig["bounce"]:
		o.light_energy = 0.0
	blob_tex = SoftMaterials.blob_texture(128, 1.5)
	peg_shadow_mat = SoftMaterials.blob_material(blob_tex, 0.42, Color(0.20, 0.14, 0.10))
	marble_shadow_mat = SoftMaterials.blob_material(blob_tex, 0.55, Color(0.20, 0.14, 0.10))
	build_board()
	build_marbles()
	build_hud()
	make_camera()
	update_scene(0.0)

# Soft gradient shadow quad facing the camera (board is in the XY plane).
func _blob(size: float, m: Material, pos: Vector3) -> MeshInstance3D:
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	var n := mi(q, m, pos)
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

func build_board() -> void:
	# Warm studio backdrop & tabletop
	box(Vector3(14.0, 12.0, 0.2), Color(0.92, 0.88, 0.82), Vector3(0, 2.5, -1.2), null, SoftMaterials.matte_floor(Color(0.90, 0.86, 0.80)))
	box(Vector3(14.0, 0.3, 8.0), Color(0.84, 0.78, 0.70), Vector3(0, -0.85, 0.5), null, SoftMaterials.matte_floor(Color(0.82, 0.76, 0.68)))

	# Main Plinko board backplate (tactile warm cream clay inside walnut wooden frame)
	var m_wood := SoftMaterials.matte_floor(Color(0.40, 0.27, 0.18))
	var m_back := SoftMaterials.matte_floor(Color(0.97, 0.95, 0.91))
	box(Vector3(4.10, 5.20, 0.16), Color(0.98, 0.96, 0.91), Vector3(0, 1.85, -0.22), null, m_back)
	# Outer walnut frame rails
	box(Vector3(0.18, 5.36, 0.44), Color(0.38, 0.25, 0.16), Vector3(-2.06, 1.85, -0.08), null, m_wood)
	box(Vector3(0.18, 5.36, 0.44), Color(0.38, 0.25, 0.16), Vector3(2.06, 1.85, -0.08), null, m_wood)
	box(Vector3(4.30, 0.18, 0.44), Color(0.38, 0.25, 0.16), Vector3(0, 4.48, -0.08), null, m_wood)
	box(Vector3(4.30, 0.20, 0.46), Color(0.38, 0.25, 0.16), Vector3(0, -0.72, -0.07), null, m_wood)

	# Top funnel chute
	var m_chute := SoftMaterials.satin_ball(Color(0.80, 0.66, 0.38), 0.42)
	var fl := box(Vector3(0.95, 0.12, 0.28), Color(0.84, 0.68, 0.34), Vector3(-0.62, 4.18, -0.02), null, m_chute)
	fl.rotation_degrees.z = -34.0
	var fr := box(Vector3(0.95, 0.12, 0.28), Color(0.84, 0.68, 0.34), Vector3(0.62, 4.18, -0.02), null, m_chute)
	fr.rotation_degrees.z = 34.0

	# Metallic brushed-gold pegs + glow rings
	var m_peg := StandardMaterial3D.new()
	m_peg.albedo_color = Color(0.86, 0.72, 0.40)
	m_peg.albedo_color = Color(0.80, 0.66, 0.38)
	m_peg.metallic = 0.35
	m_peg.roughness = 0.42

	var idx := 0
	for row in PEG_ROWS:
		var py: float = float(row["y"])
		for x_val in row["xs"]:
			var px: float = float(x_val)
			var pnode := cyl(R_PEG, 0.28, Color(0.86, 0.72, 0.40), Vector3(px, py, -0.03), null, m_peg)
			var psh := _blob(R_PEG * 3.4, peg_shadow_mat, Vector3(px + SHADOW_OFF.x, py + SHADOW_OFF.y, -0.125))
			pnode.rotation_degrees.x = 90.0
			var rmat := glow_mat(Color(1.0, 0.85, 0.32), 0.0)
			var ring := TorusMesh.new()
			ring.inner_radius = R_PEG + 0.015
			ring.outer_radius = R_PEG + 0.055
			ring.rings = 32; ring.ring_segments = 12
			var rnode := mi(ring, rmat, Vector3(px, py, 0.08))
			rnode.rotation_degrees.x = 90.0
			rnode.visible = false
			pegs.append({"pos": Vector3(px, py, 0.0), "node": pnode, "ring": rnode, "ring_mat": rmat})
			peg_hit_times[idx] = []
			idx += 1

	# Tiny angled brass deflector bumpers right over the 3 hopeful left buckets!
	var m_pin := SoftMaterials.satin_ball(SoftPalette.calm(Color(0.95, 0.30, 0.52), 0.8), 0.4)
	for bx in [-1.52, -0.88, -0.24]:
		var pin := box(Vector3(0.42, 0.065, 0.24), Color(0.95, 0.30, 0.52), Vector3(bx, 0.34, -0.02), null, m_pin)
		pin.rotation_degrees.z = -20.0
		if bx < -1.2:
			gym_pin = pin

	# 4 Bottom Buckets (y = -0.60 .. +0.20)
	# 3 narrow hopeful buckets on the left + 1 HUGE glowing magenta bucket on center-right!
	var div_xs := [-1.22, -0.58, 0.06]
	for dx in div_xs:
		box(Vector3(0.06, 0.84, 0.36), Color(0.32, 0.24, 0.18), Vector3(dx, -0.22, -0.02), null, m_wood)

	# Bucket interiors / front acrylic walls
	var b_specs := [
		{"x": -1.59, "w": 0.62, "col": Color(0.32, 0.68, 0.44)}, # GYM
		{"x": -0.90, "w": 0.58, "col": Color(0.84, 0.66, 0.24)}, # PROJECT
		{"x": -0.26, "w": 0.58, "col": Color(0.24, 0.66, 0.62)}, # SLEEP 10PM
	]
	for bs in b_specs:
		var c: Color = bs["col"]
		var cc := SoftPalette.calm(c, 0.78, 0.95)
		box(Vector3(float(bs["w"]), 0.78, 0.10), cc, Vector3(float(bs["x"]), -0.24, -0.10), null, SoftMaterials.matte_floor(cc))
		box(Vector3(float(bs["w"]), 0.10, 0.34), cc.lightened(0.12), Vector3(float(bs["x"]), 0.14, -0.01), null, SoftMaterials.satin_ball(cc.lightened(0.12), 0.45))

	# HUGE glowing neon-magenta bucket: "47 REELS IN BED" (x = 0.09 .. 1.96 -> center 1.025, width 1.86)
	reels_bucket_mat = StandardMaterial3D.new()
	reels_bucket_mat.albedo_color = Color(0.80, 0.30, 0.55)
	reels_bucket_mat.roughness = 0.5
	reels_bucket_mat.metallic_specular = 0.35
	reels_bucket_mat.emission_enabled = true
	reels_bucket_mat.emission = Color(0.86, 0.30, 0.58)
	reels_bucket_mat.emission_energy_multiplier = 0.18
	box(Vector3(1.84, 0.80, 0.14), Color(0.96, 0.16, 0.62), Vector3(1.02, -0.24, -0.08), null, reels_bucket_mat)
	# Glowing magenta rim
	var m_rim := SoftMaterials.soft_glow(Color(0.84, 0.38, 0.62), 0.25, 0.5)
	box(Vector3(1.88, 0.09, 0.36), Color(1.0, 0.30, 0.76), Vector3(1.02, 0.16, -0.01), null, m_rim)
	reels_light = omni(Color(1.0, 0.45, 0.72), 0.45, 3.2, Vector3(1.02, 0.35, 0.75), false)

func _peg_idx(row: int, col: int) -> int:
	var idx := 0
	for r in row:
		idx += PEG_ROWS[r]["xs"].size()
	return idx + col

func build_marbles() -> void:
	# 12 golden marbles with exact piecewise-parabolic peg-bounce paths!
	# Every waypoint: [t, x, y, peg_idx_or_neg1]
	# Paths tease GYM/PROJECT/SLEEP 10PM then deflect into 47 REELS IN BED!
	var routes := [
		# 1: quick right bounce
		{"drop": 0.0, "pegs": [[0,2], [1,3], [2,3], [3,4], [4,3], [5,4]], "tease": false},
		# 2: teases SLEEP 10PM -> deflects into REELS
		{"drop": 0.26, "pegs": [[0,1], [1,2], [2,1], [3,2], [4,1], [5,2]], "tease": true, "tease_x": -0.22},
		# 3: center-right bounce
		{"drop": 0.62, "pegs": [[0,2], [1,2], [2,2], [3,3], [4,2], [5,3]], "tease": false},
		# 4: teases PROJECT -> deflects right!
		{"drop": 1.46, "pegs": [[0,1], [1,1], [2,1], [3,1], [4,1], [5,1]], "tease": true, "tease_x": -0.84},
		# 5: right side fast
		{"drop": 1.94, "pegs": [[0,2], [1,3], [2,2], [3,3], [4,3], [5,4]], "tease": false},
		# 6: teases GYM -> bounces off brass deflector -> REELS!
		{"drop": 2.42, "pegs": [[0,1], [1,1], [2,0], [3,0], [4,0], [5,0]], "tease": true, "tease_x": -1.48},
		# 7: center -> right
		{"drop": 2.90, "pegs": [[0,2], [1,2], [2,2], [3,2], [4,2], [5,3]], "tease": false},
		# 8: teases SLEEP 10PM -> REELS
		{"drop": 3.38, "pegs": [[0,1], [1,2], [2,1], [3,2], [4,2], [5,2]], "tease": true, "tease_x": -0.22},
		# 9: right zig-zag
		{"drop": 3.86, "pegs": [[0,2], [1,3], [2,3], [3,3], [4,3], [5,3]], "tease": false},
		# 10: teases PROJECT -> REELS
		{"drop": 4.34, "pegs": [[0,1], [1,1], [2,1], [3,2], [4,1], [5,1]], "tease": true, "tease_x": -0.84},
		# 11: right fast
		{"drop": 4.82, "pegs": [[0,2], [1,3], [2,2], [3,4], [4,3], [5,4]], "tease": false},
		# 12: HERO LAST MARBLE -> goes all the way left, pauses 0.45s on GYM rim (7.95..8.40), then tips into REELS at 8.68!
		{"drop": 5.95, "pegs": [[0,1], [1,1], [2,0], [3,0], [4,0], [5,0]], "hero": true},
	]

	for i in routes.size():
		var r: Dictionary = routes[i]
		var mat := StandardMaterial3D.new()
		mat = SoftMaterials.satin_ball(Color(0.96, 0.74, 0.26), 0.30)
		mat.metallic = 0.25
		var sp := sph(R_MARBLE, Color(1.0, 0.80, 0.20), Vector3(0, 4.35, 0.04), null, Vector3.ONE, mat)
		sp.visible = false
		var msh := _blob(R_MARBLE * 3.6, marble_shadow_mat, Vector3(0, 4.35, -0.12))
		msh.visible = false

		var t0: float = float(r["drop"])
		var pts: Array = [{"t": t0, "p": Vector3(0.0, 4.38, 0.04), "arc": 0.0}]
		var cur_t := t0 + 0.24
		var step_dt := 0.25 if not r.get("hero", false) else 0.28
		for rc in r["pegs"]:
			var pidx := _peg_idx(int(rc[0]), int(rc[1]))
			var ppos: Vector3 = pegs[pidx]["pos"]
			var hit_p := Vector3(ppos.x, ppos.y + R_PEG + R_MARBLE * 0.92, 0.04)
			pts.append({"t": cur_t, "p": hit_p, "arc": 0.14, "peg": true, "x_off": ppos.x})
			peg_hit_times[pidx].append(cur_t)
			cur_t += step_dt

		# Pile landing position inside the huge magenta bucket (2 neat rows of 6)
		var col_i := i % 6
		var row_i := i / 6
		var land_p := Vector3(0.32 + float(col_i) * 0.27 + float(row_i) * 0.08, -0.46 + float(row_i) * 0.21, 0.04)

		var land_t := cur_t + 0.34
		if r.get("hero", false):
			# Hero marble lands right on the narrow GYM rim at 7.95s, teeters until 8.40s, then tips straight into REELS at 8.70s!
			var rim_p := Vector3(-1.55, 0.32, 0.04)
			pts.append({"t": 7.95, "p": rim_p, "arc": 0.16})
			pts.append({"t": 8.40, "p": rim_p, "arc": 0.0, "teeter": true})
			pts.append({"t": 8.70, "p": land_p, "arc": 0.42})
			land_t = 8.70
		elif r.get("tease", false):
			var tx: float = float(r["tease_x"])
			pts.append({"t": cur_t + 0.16, "p": Vector3(tx, 0.44, 0.04), "arc": 0.12})
			pts.append({"t": cur_t + 0.50, "p": land_p, "arc": 0.38})
			land_t = cur_t + 0.50
		else:
			pts.append({"t": land_t, "p": land_p, "arc": 0.18})

		marbles.append({"shadow": msh, "node": sp, "mat": mat, "pts": pts, "land_t": land_t, "land_p": land_p, "drop": t0})

func build_hud() -> void:
	build_series_tag("DDD // PHYSICS", Color(0.28, 0.22, 0.18, 0.55))

	# Top headline card
	var head := Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.14, 0.11, 0.09, 0.94)
	hsb.border_color = Color(0.96, 0.76, 0.24, 0.95)
	hsb.set_border_width_all(4)
	hsb.set_corner_radius_all(24)
	head.add_theme_stylebox_override("panel", hsb)
	head.size = Vector2(880, 96)
	head.position = Vector2(60, 122)
	ui.add_child(head)
	head_lbl = mk_label("10:00 PM  •  TONIGHT I BE PRODUCTIVE", 38, Color(1.0, 0.97, 0.90), Vector2(0, 22), font_black)
	head_lbl.size = Vector2(880, 62)
	head_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	head.add_child(head_lbl)

	# 4 Bottom Bucket Labels + Live Counters (placed cleanly in safe zone y = 1135..1245)
	var specs := [
		{"name": "GYM 6AM", "x": 42, "w": 152, "col": Color(0.28, 0.68, 0.42), "big": false},
		{"name": "TAXES", "x": 204, "w": 168, "col": Color(0.84, 0.64, 0.18), "big": false},
		{"name": "SLEEP 10", "x": 382, "w": 168, "col": Color(0.20, 0.64, 0.60), "big": false},
		{"name": "DOOMSCROLL IN BED", "x": 562, "w": 398, "col": Color(0.98, 0.18, 0.64), "big": true},
	]
	for sp in specs:
		var p := Panel.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.11, 0.09, 0.12, 0.94)
		sb.border_color = sp["col"]
		sb.set_border_width_all(4)
		sb.set_corner_radius_all(18)
		p.add_theme_stylebox_override("panel", sb)
		p.size = Vector2(float(sp["w"]), 108)
		p.position = Vector2(float(sp["x"]), 1310)
		p.pivot_offset = Vector2(float(sp["w"]) * 0.5, 54)
		ui.add_child(p)
		var nl := mk_label(String(sp["name"]), 24 if not sp["big"] else 30, sp["col"].lightened(0.28), Vector2(0, 10), font_black)
		nl.size = Vector2(float(sp["w"]), 36)
		nl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.add_child(nl)
		var cl := mk_label("0", 42 if not sp["big"] else 48, Color(0.99, 0.98, 1.0), Vector2(0, 48), font_black)
		cl.size = Vector2(float(sp["w"]), 52)
		cl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.add_child(cl)
		if sp["big"]:
			reels_count_lbl = cl
		bucket_panels.append(p)

	# Deadpan bottom card ("Gravity wins again.") — safely inside y = 1272..1422 (< 1495 safe floor!)
	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.11, 0.08, 0.12, 0.96)
	dsb.border_color = Color(1.0, 0.24, 0.68, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(26)
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(820, 148)
	end_card.position = Vector2(90, 680)
	end_card.pivot_offset = Vector2(410, 74)
	end_card.visible = false
	ui.add_child(end_card)
	var el := mk_label("3:47 AM  •  ALARM IN 2H 13M", 46, Color(1.0, 0.36, 0.42), Vector2(0, 44), font_black)
	el.size = Vector2(820, 80)
	el.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(el)

func update_scene(t: float) -> void:
	update_series_tag(t)

	# Camera: slight hero angle, gentle push-in on GYM rim during hero marble teeter (7.75..8.55s)
	var shots := [
		{"t": 0.0, "pos": Vector3(0.0, 2.05, 9.15), "target": Vector3(0.0, 1.65, 0.0), "fov": 45.0},
		{"t": 7.4, "pos": Vector3(0.0, 2.02, 8.95), "target": Vector3(0.0, 1.62, 0.0), "fov": 44.5},
		{"t": 8.0, "pos": Vector3(-0.18, 1.78, 8.35), "target": Vector3(-0.22, 1.40, 0.0), "fov": 43.5},
		{"t": 8.65, "pos": Vector3(0.0, 2.00, 9.05), "target": Vector3(0.0, 1.62, 0.0), "fov": 45.0},
		{"t": 10.0, "pos": Vector3(0.0, 2.00, 9.05), "target": Vector3(0.0, 1.62, 0.0), "fov": 45.0},
	]
	shot_cam(t, shots)

	# Update peg glow rings on hits
	for pidx in pegs.size():
		var pd: Dictionary = pegs[pidx]
		var best := 0.0
		for ht in peg_hit_times[pidx]:
			var dt := t - float(ht)
			if dt >= 0.0 and dt < 0.28:
				best = maxf(best, 1.0 - dt / 0.28)
		var rnode: MeshInstance3D = pd["ring"]
		var rmat: StandardMaterial3D = pd["ring_mat"]
		if best > 0.01:
			rnode.visible = true
			rnode.scale = Vector3.ONE * lerpf(1.38, 1.0, best)
			rmat.emission_energy_multiplier = best * 0.7
			pd["node"].scale = Vector3(1.0 + best * 0.22, 1.0, 1.0 + best * 0.22)
		else:
			rnode.visible = false
			pd["node"].scale = Vector3.ONE

	# Update 12 marbles + count how many landed in 47 REELS IN BED
	var landed := 0
	var last_land := -1.0
	for m in marbles:
		var sp: MeshInstance3D = m["node"]
		var drop_t: float = float(m["drop"])
		if t < drop_t:
			sp.visible = false
			continue
		sp.visible = true
		var land_t: float = float(m["land_t"])
		if t >= land_t:
			landed += 1
			last_land = maxf(last_land, land_t)
			var settle := clamp01((t - land_t) / 0.16)
			var bounce := sin(settle * PI) * 0.09 * (1.0 - settle)
			sp.position = m["land_p"] + Vector3(0, bounce, 0)
			_place_shadow(m)
			continue
		var pts: Array = m["pts"]
		var seg_i := 0
		for k in pts.size() - 1:
			if t >= float(pts[k]["t"]):
				seg_i = k
		var a: Dictionary = pts[seg_i]
		var b: Dictionary = pts[seg_i + 1]
		var u := seg(t, float(a["t"]), float(b["t"]))
		if b.get("teeter", false):
			# Dramatic suspense wobble on the narrow GYM rim!
			var wob := sin(u * PI * 5.0) * 0.045 + u * 0.055
			sp.position = a["p"] + Vector3(wob, absf(sin(u * PI * 5.0)) * 0.015, 0)
		else:
			var p: Vector3 = lerp3(a["p"], b["p"], u)
			var arc_h: float = float(b.get("arc", 0.14))
			p.y += 4.0 * arc_h * u * (1.0 - u)
			sp.position = p
		_place_shadow(m)

	# Update magenta bucket glow & counter punch
	var b_fl := clamp01(1.0 - (t - last_land) / 0.24) if last_land >= 0.0 else 0.0
	reels_bucket_mat.emission_energy_multiplier = 0.18 + b_fl * 0.22
	reels_light.light_energy = 0.45 + b_fl * 0.5
	reels_count_lbl.text = str(landed)
	var bp: Panel = bucket_panels[3]
	var ps := 1.0 + b_fl * 0.12
	bp.scale = Vector2(ps, ps)

	# Deadpan punchline card at 8.85s
		# Live ticking night clock as motivation drains into doomscrolling!
	if t < 2.2:
		head_lbl.text = "10:00 PM"
	elif t < 4.5:
		head_lbl.text = "11:18 PM"
	elif t < 6.8:
		head_lbl.text = "12:42 AM"
	elif t < 8.7:
		head_lbl.text = "2:19 AM"
	else:
		head_lbl.text = "3:47 AM"
		head_lbl.add_theme_color_override("font_color", Color(1.0, 0.34, 0.40))

	# Cheeky spring-flick on the GYM 6AM bumper right at 8.38s to slap the last marble into DOOMSCROLL IN BED!
	if gym_pin:
		if t >= 8.36 and t < 8.62:
			var fu := sin((t - 8.36) / 0.26 * PI)
			gym_pin.rotation_degrees.z = -20.0 - fu * 36.0
		else:
			gym_pin.rotation_degrees.z = -20.0

	if t >= 8.85:
		end_card.visible = true
		var u := back_out(seg(t, 8.85, 9.18))
		end_card.scale = Vector2(u, u)
		end_card.modulate.a = clamp01(seg(t, 8.85, 9.00))
	else:
		end_card.visible = false

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		_write_events()
		get_tree().quit()

func _place_shadow(m: Dictionary) -> void:
	var sp: MeshInstance3D = m["node"]
	var sh: MeshInstance3D = m["shadow"]
	sh.visible = sp.visible
	sh.position = Vector3(sp.position.x + SHADOW_OFF.x * 0.8, sp.position.y + SHADOW_OFF.y * 0.8, -0.12)

func _write_events() -> void:
	if events_path == "":
		return
	var f := FileAccess.open(events_path, FileAccess.WRITE)
	if f == null:
		return
	for m in marbles:
		f.store_line("drop %.4f 1.0" % float(m["drop"]))
		f.store_line("land %.4f 1.0" % float(m["land_t"]))
		for p in m["pts"]:
			if p.has("peg"):
				f.store_line("peg %.4f %.3f" % [float(p["t"]), float(p["x_off"])])
	f.store_line("flick 8.3800 1.0")
	f.store_line("end 8.8500 1.0")
	f.close()
