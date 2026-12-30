extends "res://kit/kit.gd"
# godot_09_soft: same joke/timing as godot_09_physics_todo, rebuilt with the reusable "soft look"
# (look/soft_*.gd): path-traced-style calm light, matte floor, satin balls, smooth ring,
# plus real ball-to-ball collisions. Event log for audio: -- --events=/path/events.txt
# godot_09_physics_todo: Demotivational Physics Simulation #1 — "JUST ONE SMALL TASK"
# 9.5s (285 frames @ 30fps). Dark-mode neon 3D circular arena, 35 deg top-down camera.
# Deterministic elastic ball-in-ring physics: 1 cyan ball ("1 email") splits on wall bounces
# from 1 -> 2 -> 4 -> 9 -> 19 -> 47 while the ring heats cyan -> amber -> red, then bursts at 7.85s.

const TOTAL := 9.5
const FPS := 30.0
const R_ARENA := 1.68
const R_BALL := 0.145
const RING_SEGS := 16
const BURST_T := 7.85

var frame := 0

# Precomputed frame states: array of frame dicts
var sim_frames: Array = []
var ring_segs: Array = []
var ring_mats: Array = []
var ball_nodes: Array = []
var ball_shadows: Array = []
var ball_mats: Array = []
var arena_light: OmniLight3D
var ring_smooth: MeshInstance3D
var ring_smooth_mat: StandardMaterial3D
var soft_rig: Dictionary = {}
var blob_tex: Texture2D
var events: Array = [] # [kind, t, strength]
var events_path := ""
const BALL_BALL := true

# 2D HUD
var counter_panel: Panel
var counter_lbl: Label
var email_tag: Panel
var email_lbl: Label
var popup_nodes: Array = [] # [{panel, lbl, born, x3, z3}]
var popup_events: Array = [] # [{t, text, x, z, col}]
var end_card: Panel
var end_title: Label
var end_sub: Label

const TASK_LABELS := [
	"forgot password",
	"2FA to old phone",
	"quick 5-min sync",
	"update required",
	"restart laptop",
	"47 unread Slack",
	"wrong Figma link",
	"calendar invite",
	"existential dread",
]

const BALL_PALETTE := [
	Color(0.18, 0.92, 1.00), # cyan
	Color(0.32, 0.98, 0.68), # mint
	Color(0.98, 0.86, 0.24), # gold
	Color(1.00, 0.56, 0.18), # amber-orange
	Color(1.00, 0.26, 0.64), # hot pink
	Color(1.00, 0.22, 0.26), # crimson
]

func _ready() -> void:
	load_kit_fonts()
	for a in OS.get_cmdline_user_args():
		if a.trim_prefix("--").begins_with("events="):
			events_path = a.trim_prefix("--").substr(7)
	var fwd := RenderingServer.get_current_rendering_method() != "gl_compatibility"
	env = SoftEnvironment.attach(self, "forward" if fwd else "compat")
	soft_rig = SoftLighting.build(self, fwd)
	lights = soft_rig
	blob_tex = SoftMaterials.blob_texture(128, 1.7)
	build_arena()
	presimulate()
	build_balls()
	build_hud()
	make_camera()
	update_scene(0.0)

func build_arena() -> void:
	# Clean matte floor, slightly lighter and less saturated than the old navy, no grid, no guide circles.
	var floor_col := Color(0.25, 0.28, 0.36)
	box(Vector3(16.0, 0.16, 16.0), floor_col, Vector3(0, -0.08, 0), null, SoftMaterials.matte_floor(floor_col))

	# Smooth ring wall (single mesh, 192 segments) visible until the burst.
	ring_smooth_mat = SoftMaterials.soft_glow(Color(0.16, 0.90, 1.0), 0.55, 0.5)
	ring_smooth = mi(SoftMeshes.ring_wall(R_ARENA - 0.005, R_ARENA + 0.125, 0.24, 192), ring_smooth_mat, Vector3(0, 0.12, 0))

	# 16 curved segments, hidden until the burst, then fly outward like the original.
	var seg_arc := TAU / float(RING_SEGS)
	for i in RING_SEGS:
		var ang := (float(i) + 0.5) * seg_arc
		var pivot := Node3D.new()
		pivot.position = Vector3(cos(ang) * (R_ARENA + 0.06), 0.12, sin(ang) * (R_ARENA + 0.06))
		pivot.rotation.y = -ang + PI * 0.5
		pivot.visible = false
		add_child(pivot)
		var mat := SoftMaterials.soft_glow(Color(0.16, 0.90, 1.0), 0.55, 0.5)
		ring_mats.append(mat)
		var a0 := float(i) * seg_arc - ang
		var msh := SoftMeshes.ring_segment(R_ARENA - 0.005, R_ARENA + 0.125, 0.24, a0, a0 + seg_arc, 12)
		# ring_segment is built in world orientation around its centre; undo the pivot yaw
		var seg_mi := mi(msh, mat, Vector3.ZERO, pivot)
		seg_mi.rotation.y = ang - PI * 0.5
		ring_segs.append({"node": pivot, "ang": ang, "base": pivot.position})

	arena_light = omni(Color(0.20, 0.88, 1.0), 0.0, 8.0, Vector3(0, 1.4, 0), false)

func presimulate() -> void:
	var dt := 1.0 / 120.0
	var total_frames := int(round(TOTAL * FPS)) + 1
	var cur_balls: Array = [
		{"x": 0.85, "z": 0.35, "vx": 4.4, "vz": 2.2, "born": 0.0, "last_hit": -1.0}
	]
	var spawn_cooldown := 0.0
	var flash_t := -1.0
	var milestone_counts := [2, 3, 4, 7, 11, 17, 25, 35, 45]
	var next_m := 0

	# Store frame 0
	sim_frames.append({"balls": _clone_balls(cur_balls), "count": 1, "flash": -1.0})

	for f in range(1, total_frames + 1):
		for _sub in 4:
			var t := (float(f - 1) + float(_sub + 1) * 0.25) / FPS
			var max_r := R_ARENA - R_BALL
			for i in cur_balls.size():
				var b: Dictionary = cur_balls[i]
				b["x"] = float(b["x"]) + float(b["vx"]) * dt
				b["z"] = float(b["z"]) + float(b["vz"]) * dt
				if t < BURST_T:
					var dist := sqrt(float(b["x"]) * float(b["x"]) + float(b["z"]) * float(b["z"]))
					if dist > max_r and dist > 1e-5:
						var nx := float(b["x"]) / dist
						var nz := float(b["z"]) / dist
						b["x"] = nx * max_r
						b["z"] = nz * max_r
						var dot := float(b["vx"]) * nx + float(b["vz"]) * nz
						if dot > 0.0:
							b["vx"] = float(b["vx"]) - 2.0 * dot * nx
							b["vz"] = float(b["vz"]) - 2.0 * dot * nz
							var ang := 0.16 if (i % 2 == 0) else -0.16
							var ca := cos(ang); var sa := sin(ang)
							var nvx := float(b["vx"]) * ca - float(b["vz"]) * sa
							var nvz := float(b["vx"]) * sa + float(b["vz"]) * ca
							b["vx"] = nvx; b["vz"] = nvz
							b["last_hit"] = t
							flash_t = t
							events.append(["wall", t, sqrt(float(b["vx"]) * float(b["vx"]) + float(b["vz"]) * float(b["vz"]))])

							var target_c := mini(47, int(floor(1.0 + 46.0 * pow(maxf(0.0, (t - 0.25) / 7.45), 1.85))))
							if cur_balls.size() < 47 and (cur_balls.size() <= target_c or (cur_balls.size() < 4 and t - spawn_cooldown > 0.32)):
								var sp_ang := atan2(float(b["vz"]), float(b["vx"])) + (0.55 if (cur_balls.size() % 2 == 0) else -0.55)
								var spd := 2.6 + float(cur_balls.size() % 5) * 0.22
								cur_balls.append({
									"x": float(b["x"]) - nx * 0.12,
									"z": float(b["z"]) - nz * 0.12,
									"vx": cos(sp_ang) * spd,
									"vz": sin(sp_ang) * spd,
									"born": t,
									"last_hit": t,
								})
								spawn_cooldown = t
								events.append(["spawn", t, float(cur_balls.size())])
								if next_m < milestone_counts.size() and cur_balls.size() >= milestone_counts[next_m]:
									var lbl_txt: String = TASK_LABELS[next_m]
									var col: Color = BALL_PALETTE[mini(BALL_PALETTE.size() - 1, next_m / 2)]
									popup_events.append({"t": t, "text": lbl_txt, "x": float(b["x"]), "z": float(b["z"]), "col": col})
									next_m += 1
				else:
					# Burst: mild radial boost right at burst, then smooth floor drag
					if t < BURST_T + 0.03:
						var d2 := maxf(0.15, sqrt(float(b["x"]) * float(b["x"]) + float(b["z"]) * float(b["z"])))
						b["vx"] = float(b["vx"]) + (float(b["x"]) / d2) * 1.65 * dt * 30.0
						b["vz"] = float(b["vz"]) + (float(b["z"]) / d2) * 1.65 * dt * 30.0
					b["vx"] = float(b["vx"]) * (1.0 - 0.65 * dt)
					b["vz"] = float(b["vz"]) * (1.0 - 0.65 * dt)
		if BALL_BALL:
			_collide_pairs(cur_balls, float(f) / FPS)
		sim_frames.append({"balls": _clone_balls(cur_balls), "count": cur_balls.size(), "flash": flash_t})
	_write_events()

# Equal-mass elastic collisions between balls (they used to pass through each other).
func _collide_pairs(balls: Array, t: float) -> void:
	var min_d := R_BALL * 2.0
	for it in 6:
		for i in balls.size():
			for j in range(i + 1, balls.size()):
				var a: Dictionary = balls[i]
				var b: Dictionary = balls[j]
				var dx := float(b["x"]) - float(a["x"])
				var dz := float(b["z"]) - float(a["z"])
				var d := sqrt(dx * dx + dz * dz)
				if d >= min_d or d < 1e-6:
					continue
				var nx := dx / d
				var nz := dz / d
				var push := (min_d - d) * 0.5
				a["x"] = float(a["x"]) - nx * push
				a["z"] = float(a["z"]) - nz * push
				b["x"] = float(b["x"]) + nx * push
				b["z"] = float(b["z"]) + nz * push
				var rvx := float(b["vx"]) - float(a["vx"])
				var rvz := float(b["vz"]) - float(a["vz"])
				var vn := rvx * nx + rvz * nz
				if vn < 0.0:
					var e := 0.92
					var imp := -(1.0 + e) * vn * 0.5
					a["vx"] = float(a["vx"]) - imp * nx
					a["vz"] = float(a["vz"]) - imp * nz
					b["vx"] = float(b["vx"]) + imp * nx
					b["vz"] = float(b["vz"]) + imp * nz
					if it == 0 and -vn > 0.35:
						events.append(["bb", t, -vn])
						a["last_bb"] = t
						b["last_bb"] = t

func _write_events() -> void:
	if events_path == "":
		return
	var f := FileAccess.open(events_path, FileAccess.WRITE)
	# positions per frame, for checking overlaps and collisions
	for fi in sim_frames.size():
		var line := "pos %d" % fi
		for b in sim_frames[fi]["balls"]:
			line += " %.4f,%.4f" % [float(b["x"]), float(b["z"])]
		f.store_line(line)
	for e in events:
		f.store_line("%s %.4f %.3f" % [e[0], e[1], e[2]])
	f.close()

func _clone_balls(arr: Array) -> Array:
	var out: Array = []
	for b in arr:
		out.append({"x": b["x"], "z": b["z"], "born": b["born"], "last_hit": b["last_hit"]})
	return out

func build_balls() -> void:
	for i in 47:
		var t_col := float(i) / 46.0
		var idx := mini(BALL_PALETTE.size() - 2, int(floor(t_col * float(BALL_PALETTE.size() - 1))))
		var frac := t_col * float(BALL_PALETTE.size() - 1) - float(idx)
		var col: Color = BALL_PALETTE[idx].lerp(BALL_PALETTE[idx + 1], frac)
		col = SoftPalette.calm(col, 0.86, 0.88)
		var mat := SoftMaterials.satin_ball(col, 0.36)
		ball_mats.append(mat)
		var sp := sph(R_BALL, col, Vector3(0, R_BALL, 0), null, Vector3.ONE, mat)
		sp.visible = (i == 0)
		ball_nodes.append(sp)
		# wide, soft contact shadow (radial gradient quad)
		var q := PlaneMesh.new()
		q.size = Vector2(R_BALL * 5.2, R_BALL * 5.2)
		var sh := mi(q, SoftMaterials.blob_material(blob_tex, 0.80), Vector3(0, 0.006, 0))
		sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		sh.visible = (i == 0)
		ball_shadows.append(sh)

func build_hud() -> void:
	build_series_tag("DDD // PHYSICS", Color(0.75, 0.90, 1.0, 0.50))

	# Top headline pill (safe zone: x=68..932, y=130..226)
	var head := Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.05, 0.06, 0.11, 0.92)
	hsb.border_color = Color(0.20, 0.90, 1.0, 0.88)
	hsb.set_border_width_all(4)
	hsb.set_corner_radius_all(24)
	head.add_theme_stylebox_override("panel", hsb)
	head.size = Vector2(860, 96)
	head.position = Vector2(68, 128)
	ui.add_child(head)
	var hlbl := mk_label("BOSS (4:58 PM): quick 2-min favor?", 42, Color(0.97, 0.98, 1.0), Vector2(0, 14), font_black)
	hlbl.size = Vector2(860, 74)
	hlbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	head.add_child(hlbl)

	# Live task counter pill
	counter_panel = Panel.new()
	var csb := StyleBoxFlat.new()
	csb.bg_color = Color(0.06, 0.08, 0.14, 0.92)
	csb.border_color = Color(0.20, 0.90, 1.0, 0.90)
	csb.set_border_width_all(4)
	csb.set_corner_radius_all(20)
	counter_panel.add_theme_stylebox_override("panel", csb)
	counter_panel.size = Vector2(360, 76)
	counter_panel.position = Vector2(318, 244)
	counter_panel.pivot_offset = Vector2(180, 38)
	ui.add_child(counter_panel)
	counter_lbl = mk_label("TASKS: 1", 44, Color(0.24, 0.94, 1.0), Vector2(0, 10), font_black)
	counter_lbl.size = Vector2(360, 58)
	counter_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	counter_panel.add_child(counter_lbl)

	# Ball #0 initial tag ("1 email")
	email_tag = Panel.new()
	var esb := StyleBoxFlat.new()
	esb.bg_color = Color(0.04, 0.08, 0.14, 0.92)
	esb.border_color = Color(0.20, 0.92, 1.0, 0.95)
	esb.set_border_width_all(3)
	esb.set_corner_radius_all(14)
	email_tag.add_theme_stylebox_override("panel", esb)
	email_tag.size = Vector2(210, 56)
	ui.add_child(email_tag)
	email_lbl = mk_label("1 quick email", 28, Color(0.95, 0.99, 1.0), Vector2(0, 8), font_bold)
	email_lbl.size = Vector2(210, 42)
	email_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	email_tag.add_child(email_lbl)

	# Pool of 5 reusable floating task popups
	for _i in 5:
		var pp := Panel.new()
		var psb := StyleBoxFlat.new()
		psb.bg_color = Color(0.05, 0.06, 0.12, 0.92)
		psb.border_color = Color(1.0, 0.65, 0.25, 0.92)
		psb.set_border_width_all(3)
		psb.set_corner_radius_all(14)
		pp.add_theme_stylebox_override("panel", psb)
		pp.size = Vector2(290, 54)
		pp.visible = false
		ui.add_child(pp)
		var pl := mk_label("", 28, Color(0.98, 0.98, 1.0), Vector2(0, 9), font_bold)
		pl.size = Vector2(290, 38)
		pl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		pp.add_child(pl)
		popup_nodes.append({"panel": pp, "lbl": pl, "sb": psb})

	# Deadpan climax card ("Just one quick thing.")
	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.05, 0.04, 0.09, 0.96)
	dsb.border_color = Color(1.0, 0.26, 0.34, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(28)
	dsb.shadow_color = Color(1.0, 0.18, 0.28, 0.40)
	dsb.shadow_size = 24
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(840, 196)
	end_card.position = Vector2(80, 790)
	end_card.pivot_offset = Vector2(420, 98)
	end_card.visible = false
	ui.add_child(end_card)

	end_title = mk_label("BOSS (5:47 PM):", 38, Color(0.99, 0.98, 1.0), Vector2(0, 34), font_black)
	end_title.size = Vector2(840, 76)
	end_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(end_title)
	end_sub = mk_label("\"also one more quick thing...\"", 40, Color(1.0, 0.44, 0.50), Vector2(0, 122), font_bold)
	end_sub.size = Vector2(840, 44)
	end_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(end_sub)

func update_scene(t: float) -> void:
	update_series_tag(t)
	var fi := clampi(int(round(t * FPS)), 0, sim_frames.size() - 1)
	var st: Dictionary = sim_frames[fi]
	var cur: Array = st["balls"]
	var cnt: int = int(st["count"])
	var flash_t: float = float(st["flash"])
	var heat := clamp01(float(cnt - 1) / 46.0)

	# Ring heat color: cyan -> amber -> crimson + white flash on hit
	var base_ring: Color
	if heat < 0.45:
		base_ring = Color(0.16, 0.90, 1.0).lerp(Color(1.0, 0.70, 0.16), heat / 0.45)
	else:
		base_ring = Color(1.0, 0.70, 0.16).lerp(Color(1.0, 0.18, 0.24), (heat - 0.45) / 0.55)
	var fl := clamp01(1.0 - (t - flash_t) / 0.14) if flash_t >= 0.0 else 0.0
	var ring_col := base_ring.lerp(Color(1.0, 1.0, 1.0), fl * 0.55)
	var burst_u := maxf(0.0, t - BURST_T)
	var ring_e := lerpf(0.45, 0.75, heat) + fl * 0.35
	ring_col = SoftPalette.lift(SoftPalette.calm(ring_col, 0.62, 1.0), 0.18)
	ring_smooth_mat.albedo_color = ring_col
	ring_smooth_mat.emission = ring_col
	ring_smooth_mat.emission_energy_multiplier = ring_e
	ring_smooth.visible = burst_u <= 0.0
	SoftLighting.tint_bounce(soft_rig, ring_col, lerpf(0.30, 0.55, heat) * (1.0 if burst_u <= 0.0 else maxf(0.0, 1.0 - burst_u * 1.5)))

	# Ring segments (intact before BURST_T, explode outward after BURST_T!)
	for i in RING_SEGS:
		var seg_d: Dictionary = ring_segs[i]
		var n: Node3D = seg_d["node"]
		var ang: float = float(seg_d["ang"])
		var base_p: Vector3 = seg_d["base"]
		var mat: StandardMaterial3D = ring_mats[i]
		n.visible = burst_u > 0.0
		mat.albedo_color = ring_col
		mat.emission = ring_col
		mat.emission_energy_multiplier = ring_e * maxf(0.15, 1.0 - burst_u * 0.75)
		if burst_u <= 0.0:
			var vib := (0.018 * heat * heat) if cnt >= 25 else 0.0
			n.position = base_p + Vector3(sin(t * 70.0 + float(i)) * vib, 0, cos(t * 64.0 + float(i)) * vib)
			n.rotation = Vector3(0, -ang + PI * 0.5, 0)
			n.scale = Vector3.ONE * (1.0 + fl * 0.04)
		else:
			var out_d := burst_u * (3.2 + float(i % 3) * 0.65)
			n.position = base_p + Vector3(cos(ang) * out_d, maxf(-0.08, burst_u * 0.8 - burst_u * burst_u * 1.9), sin(ang) * out_d)
			n.rotation = Vector3(burst_u * (2.5 if i % 2 == 0 else -2.5), -ang + PI * 0.5 + burst_u * 1.8, burst_u * 1.6)
			n.scale = Vector3.ONE * maxf(0.01, 1.0 - burst_u * 0.45)

	# Update balls
	for i in 47:
		var sp: MeshInstance3D = ball_nodes[i]
		var sh: Node3D = ball_shadows[i]
		if i < cur.size():
			var b: Dictionary = cur[i]
			sp.visible = true
			sh.visible = true
			var age := maxf(0.0, t - float(b["born"]))
			var pop_s := 1.0 if i == 0 else (back_out(clamp01(age / 0.14)) if age < 0.14 else 1.0)
			var hit_age := t - float(b["last_hit"])
			var sq := 0.0
			if hit_age >= 0.0 and hit_age < 0.14:
				sq = sin(hit_age / 0.14 * PI) * 0.24
			sp.position = Vector3(float(b["x"]), R_BALL * (1.0 - sq * 0.35), float(b["z"]))
			sp.scale = Vector3((1.0 + sq) * pop_s, (1.0 - sq * 0.7) * pop_s, (1.0 + sq) * pop_s)
			sh.position = Vector3(float(b["x"]) - 0.05, 0.006, float(b["z"]) - 0.07)
			sh.scale = Vector3.ONE * pop_s
			var mat: StandardMaterial3D = ball_mats[i]
			pass
		else:
			sp.visible = false
			sh.visible = false

	# Camera: 35-deg top-down hero angle with subtle push-in and burst jolt
	var shots := [
		{"t": 0.0, "pos": Vector3(0.0, 6.25, 5.20), "target": Vector3(0.0, -0.10, 0.22), "fov": 44.0},
		{"t": 7.6, "pos": Vector3(0.0, 5.95, 4.95), "target": Vector3(0.0, -0.10, 0.22), "fov": 43.0},
		{"t": 8.2, "pos": Vector3(0.0, 6.50, 5.45), "target": Vector3(0.0, -0.10, 0.22), "fov": 45.0},
		{"t": 9.5, "pos": Vector3(0.0, 6.55, 5.50), "target": Vector3(0.0, -0.10, 0.22), "fov": 45.0},
	]
	var shake := Vector3.ZERO
	if fl > 0.1 and t < BURST_T:
		shake = Vector3(sin(t * 140.0), cos(t * 125.0), 0) * (0.012 + 0.018 * heat) * fl
	elif t >= BURST_T and t < BURST_T + 0.35:
		var bs := 1.0 - (t - BURST_T) / 0.35
		shake = Vector3(sin(t * 160.0), cos(t * 140.0), 0) * 0.095 * bs
	shot_cam(t, shots, shake)

	# Counter HUD update
	if t >= BURST_T + 0.15:
		var ov := int(47 + pow((t - BURST_T - 0.15) * 28.0, 2.1))
		counter_lbl.text = "OPEN TABS: %s" % ("999+" if ov >= 999 else str(ov))
	else:
		counter_lbl.text = "TASKS: %d" % cnt
	counter_lbl.add_theme_color_override("font_color", base_ring)
	var csb: StyleBoxFlat = counter_panel.get_theme_stylebox("panel")
	csb.border_color = base_ring
	var c_punch := 1.0 + 0.12 * fl
	counter_panel.scale = Vector2(c_punch, c_punch)

	# Ball #0 "1 email" projected tag (visible 0.0..2.1s)
	if t < 2.15 and cur.size() > 0:
		var b0: Dictionary = cur[0]
		var sp2 := cam.unproject_position(Vector3(float(b0["x"]), 0.36, float(b0["z"])))
		email_tag.visible = true
		email_tag.position = Vector2(clampf(sp2.x - 105.0, 60.0, 740.0), clampf(sp2.y - 68.0, 350.0, 1340.0))
		email_tag.modulate.a = 1.0 - ease_io(seg(t, 1.75, 2.15))
	else:
		email_tag.visible = false

	# Floating milestone task popups (max 5 active, rise & fade cleanly)
	var active: Array = []
	for ev in popup_events:
		var age := t - float(ev["t"])
		if age >= 0.0 and age < 1.35 and t < BURST_T + 0.1:
			active.append({"ev": ev, "age": age})
	for k in popup_nodes.size():
		var slot: Dictionary = popup_nodes[k]
		var pp: Panel = slot["panel"]
		if k < active.size():
			var item: Dictionary = active[active.size() - 1 - k]
			var ev: Dictionary = item["ev"]
			var age: float = float(item["age"])
			pp.visible = true
			var lbl: Label = slot["lbl"]
			lbl.text = "+ " + String(ev["text"])
			var sb: StyleBoxFlat = slot["sb"]
			sb.border_color = ev["col"]
			var p2 := cam.unproject_position(Vector3(float(ev["x"]), 0.25, float(ev["z"])))
			var rise := ease_out(clamp01(age / 1.35)) * 110.0
			# Stagger vertically slightly by slot k so labels never stack on top of each other
			var px := clampf(p2.x - 145.0, 56.0, 650.0)
			var py := clampf(p2.y - 44.0 - rise - float(k) * 28.0, 355.0, 1360.0)
			pp.position = Vector2(px, py)
			var a := clamp01(age / 0.12) * (1.0 - ease_io(seg(age, 0.90, 1.35)))
			pp.modulate.a = a
		else:
			pp.visible = false

	# Climax deadpan card at 8.05s
	if t >= 8.05:
		end_card.visible = true
		var u := back_out(seg(t, 8.05, 8.38))
		end_card.scale = Vector2(u, u)
		end_card.modulate.a = clamp01(seg(t, 8.05, 8.20))
	else:
		end_card.visible = false

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit()
