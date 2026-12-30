extends "res://kit/kit.gd"
# godot_16_quick_sync: work story. "Quick 15-min sync" that runs 1h 47m and ends with another meeting.
# 0.0s opens mid-pain: 2:00 PM, laptop shows a video call "QUICK 15-MIN SYNC", Milo hopeful with coffee.
# 2.2-6.4s the clock runs 2:47 -> 3:58, the call fills with participants, Milo sinks lower and lower.
# 6.4-10s 3:58 PM: "Great sync! Let's put a follow-up in for tomorrow." Milo slides down out of frame.

const MiloRig := preload("res://kit/milo.gd")
const TOTAL := 10.0
var frame := 0

var milo: Node3D
var laptop_lid: Node3D
var wall_clock_lbl: Label3D
var window_glass: MeshInstance3D
var lamp_light: OmniLight3D
var screen_lbl: Label3D
var tiles: Array = []
var coffee: Node3D

var banner: Panel
var banner_lbl: Label
var call: Panel
var call_sb: StyleBoxFlat
var call_from: Label
var call_msg: Label

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.08, 0.09, 0.14), Color(0.55, 0.56, 0.65), 0.45, 0.96)
	build_light_rig(
		Color(1.0, 0.93, 0.82), 1.15, Vector3(-38, -32, 0),
		Color(0.62, 0.76, 1.0), 0.75, Vector3(-18, 148, 0),
		Color(0.95, 0.82, 0.70), 0.32
	)
	build_desk_set()
	build_series_tag("DDD // MILO", Color(0.95, 0.95, 0.98, 0.55))
	build_hud()
	make_camera()
	update_scene(0.0)

func build_desk_set() -> void:
	box(Vector3(10, 6.5, 0.12), Color(0.24, 0.25, 0.32), Vector3(0, 3.0, -1.65))
	box(Vector3(10, 0.12, 8), Color(0.22, 0.17, 0.14), Vector3(0, -0.06, 0))

	box(Vector3(1.12, 1.45, 0.06), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.58))
	window_glass = box(Vector3(0.98, 1.30, 0.02), Color(0.52, 0.76, 0.98), Vector3(-0.95, 2.25, -1.54), null, glow_mat(Color(0.52, 0.76, 0.98), 0.95))
	box(Vector3(0.035, 1.30, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51))
	box(Vector3(0.98, 0.035, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51))

	var wclk := Node3D.new(); wclk.position = Vector3(0.38, 2.25, -1.55); add_child(wclk)
	box(Vector3(1.15, 0.56, 0.10), Color(0.11, 0.11, 0.15), Vector3.ZERO, wclk, gloss(Color(0.11, 0.11, 0.15), 0.25))
	box(Vector3(1.03, 0.44, 0.02), Color(0.04, 0.05, 0.07), Vector3(0, 0, 0.055), wclk, unshaded(Color(0.04, 0.05, 0.07)))
	wall_clock_lbl = label3d("2:00", 155, Color(0.36, 0.96, 0.76), Vector3(0, 0.01, 0.075), wclk, font_black)

	box(Vector3(0.76, 0.85, 0.10), Color(0.16, 0.17, 0.22), Vector3(-0.04, 0.96, -0.78))
	milo = MiloRig.new()
	milo.position = Vector3(-0.04, 0.52, -0.44)
	add_child(milo)
	milo.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), false, false, 1.05)

	box(Vector3(2.45, 0.10, 0.96), Color(0.44, 0.30, 0.20), Vector3(0, 0.78, 0.15))
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(-1.12, 0.38, 0.15))
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(1.12, 0.38, 0.15))

	var lap := Node3D.new(); lap.position = Vector3(-0.04, 0.84, 0.08); add_child(lap)
	box(Vector3(0.68, 0.03, 0.44), Color(0.76, 0.78, 0.82), Vector3.ZERO, lap, gloss(Color(0.76, 0.78, 0.82), 0.30))
	box(Vector3(0.58, 0.01, 0.26), Color(0.18, 0.19, 0.23), Vector3(0, 0.016, 0.03), lap)
	laptop_lid = Node3D.new(); laptop_lid.position = Vector3(0, 0.015, -0.21); lap.add_child(laptop_lid)
	laptop_lid.rotation_degrees.x = 16.0
	box(Vector3(0.68, 0.44, 0.024), Color(0.74, 0.76, 0.80), Vector3(0, 0.22, 0), laptop_lid, gloss(Color(0.74, 0.76, 0.80), 0.30))
	sph(0.042, Color(0.95, 0.96, 1.0), Vector3(0, 0.22, -0.014), laptop_lid, Vector3(1, 1, 0.2), glow_mat(Color(0.95, 0.96, 1.0), 1.1))

	coffee = Node3D.new(); coffee.position = Vector3(0.68, 0.83, 0.20); add_child(coffee)
	cyl(0.085, 0.18, Color(0.92, 0.88, 0.80), Vector3(0, 0.09, 0), coffee, gloss(Color(0.92, 0.88, 0.80), 0.28))
	cyl(0.072, 0.02, Color(0.22, 0.13, 0.08), Vector3(0, 0.175, 0), coffee)

	cyl(0.11, 0.04, Color(0.78, 0.64, 0.36), Vector3(-0.82, 0.85, -0.12), null, gloss(Color(0.78, 0.64, 0.36), 0.3))
	cyl(0.024, 0.56, Color(0.78, 0.64, 0.36), Vector3(-0.82, 1.12, -0.12))
	var lshade := CylinderMesh.new(); lshade.top_radius = 0.08; lshade.bottom_radius = 0.18; lshade.height = 0.20
	mi(lshade, gloss(Color(0.20, 0.36, 0.32), 0.3), Vector3(-0.72, 1.40, -0.12)).rotation_degrees.z = -24.0
	lamp_light = omni(Color(1.0, 0.82, 0.52), 1.2, 4.5, Vector3(-0.62, 1.32, 0.0), false)

func _panel(size: Vector2, pos: Vector2, bg: Color, border: Color, radius: int) -> Array:
	var p := Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(4)
	sb.set_corner_radius_all(radius)
	p.add_theme_stylebox_override("panel", sb)
	p.size = size
	p.position = pos
	p.pivot_offset = size * 0.5
	ui.add_child(p)
	return [p, sb]

func build_hud() -> void:
	var b := _panel(Vector2(900, 120), Vector2(90, 150), Color(0.07, 0.08, 0.12, 0.90), Color(0.36, 0.96, 0.76, 0.9), 22)
	banner = b[0]
	banner_lbl = mk_label("2:00 PM  •  QUICK 15-MIN SYNC", 48, Color(0.98, 0.98, 1.0), Vector2(0, 0), font_black)
	banner_lbl.size = Vector2(900, 120)
	banner_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	banner.add_child(banner_lbl)

	var c := _panel(Vector2(860, 250), Vector2(110, 300), Color(0.10, 0.11, 0.16, 0.95), Color(0.45, 0.78, 1.0, 0.9), 30)
	call = c[0]
	call_sb = c[1]
	call_from = mk_label("VIDEO CALL  •  2 PEOPLE", 32, Color(0.55, 0.82, 1.0), Vector2(40, 18), font_bold)
	call.add_child(call_from)
	call_msg = mk_label("Agenda: one quick update", 52, Color(0.98, 0.99, 1.0), Vector2(40, 66), font_black)
	call.add_child(call_msg)
	var cols := [Color(0.95, 0.62, 0.45), Color(0.55, 0.80, 0.62), Color(0.80, 0.66, 0.92), Color(0.95, 0.82, 0.45),
		Color(0.52, 0.72, 0.95), Color(0.92, 0.55, 0.66), Color(0.62, 0.86, 0.84), Color(0.86, 0.74, 0.58)]
	for i in 8:
		var tile := Panel.new()
		var ts := StyleBoxFlat.new(); ts.bg_color = cols[i]; ts.set_corner_radius_all(12)
		tile.add_theme_stylebox_override("panel", ts)
		tile.size = Vector2(86, 64)
		tile.position = Vector2(40 + i * 98, 160)
		call.add_child(tile)
		var head := Panel.new()
		var hs := StyleBoxFlat.new(); hs.bg_color = Color(0.16, 0.14, 0.16, 0.75); hs.set_corner_radius_all(14)
		head.add_theme_stylebox_override("panel", hs)
		head.size = Vector2(28, 28); head.position = Vector2(29, 10)
		tile.add_child(head)
		var body := Panel.new()
		var bs := StyleBoxFlat.new(); bs.bg_color = Color(0.16, 0.14, 0.16, 0.75); bs.set_corner_radius_all(10)
		body.add_theme_stylebox_override("panel", bs)
		body.size = Vector2(50, 20); body.position = Vector2(18, 42)
		tile.add_child(body)
		tiles.append(tile)

func update_scene(t: float) -> void:
	update_series_tag(t)
	var sink := 0.0
	var people := 2
	if t < 2.2:
		# Opens mid-pain: 47 minutes into the "quick 15-min sync"
		wall_clock_lbl.text = "2:47"
		wall_clock_lbl.modulate = Color(1.0, 0.62, 0.36)
		banner_lbl.text = "47 MIN INTO THE 15-MIN SYNC"
		call_from.text = "VIDEO CALL  •  5 PEOPLE"
		call_msg.text = "\"Just to build on that...\""
		call_msg.add_theme_font_size_override("font_size", 52)
		people = 5
		call.scale = Vector2.ONE * (1.0 + 0.06 * spring(t, 0.05, 16.0, 8.0))
		sink = 0.35
		milo.set_expression("deadpan")
		milo.look(0.0, -0.3, 1.0)
		milo.set_head_rot(Vector3(12, 0, 3))
		milo.set_arms(Vector3(-48, 12, 8), Vector3(-48, -12, -8), Vector3(-35, 0, 0), Vector3(-35, 0, 0))
	elif t < 6.4:
		var steps := [[2.2, "2:47", "47 MIN IN  •  STILL ON THE AGENDA", 5], [3.6, "3:15", "1 HR 15 MIN IN  •  STILL ON THE AGENDA", 7], [5.0, "3:41", "1 HR 41 MIN IN  •  STILL ON THE AGENDA", 9]]
		wall_clock_lbl.text = "2:47"
		banner_lbl.text = "47 MIN IN  •  STILL ON THE AGENDA"
		people = 5
		for s in steps:
			if t >= s[0]:
				wall_clock_lbl.text = s[1]
				banner_lbl.text = s[2]
				people = s[3]
		wall_clock_lbl.modulate = Color(1.0, 0.62, 0.36) if t < 3.6 else Color(1.0, 0.40, 0.36)
		call_from.text = "VIDEO CALL  •  %d PEOPLE" % people
		call_msg.text = "\"Just to build on that...\""
		call.scale = Vector2.ONE
		sink = ease_io(seg(t, 2.2, 6.4))
		milo.set_expression("deadpan" if t < 4.4 else "defeated")
		milo.look(0.0, -0.3, 1.0)
		milo.set_head_rot(Vector3(10 + 8 * sink, 0, 5 * sink))
		milo.set_arms(Vector3(-48, 12, 8), Vector3(-48, -12, -8), Vector3(-35, 0, 0), Vector3(-35, 0, 0))
	else:
		wall_clock_lbl.text = "3:58"
		wall_clock_lbl.modulate = Color(1.0, 0.40, 0.36)
		banner_lbl.text = "3:58 PM  •  1 HR 58 MIN IN"
		banner.scale = Vector2.ONE * (1.0 + 0.06 * spring(t, 6.4, 16.0, 8.0))
		people = 8
		call_from.text = "VIDEO CALL  •  8 PEOPLE"
		call_msg.text = "\"Great sync! Follow-up tomorrow?\""
		call_msg.add_theme_font_size_override("font_size", 46)
		call.scale = Vector2.ONE * (1.0 + 0.07 * spring(t, 6.45, 16.0, 8.0))
		sink = 1.0 + 0.9 * ease_in(seg(t, 7.4, 9.2))
		milo.set_expression("defeated")
		milo.set_head_rot(Vector3(16, 0, 6))
		milo.set_arms(Vector3(-20, 10, 10), Vector3(-20, -10, -10))
	for i in tiles.size():
		var tl: Panel = tiles[i]
		tl.visible = i < people
	milo.position.y = 0.52 - 0.16 * minf(sink, 1.0) - 0.75 * maxf(0.0, sink - 1.0)
	milo.breathe(t, 0.014, 1.8)

	var shots := [
		{"t": 0.0, "pos": Vector3(0.04, 1.58, 5.15), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 2.2, "pos": Vector3(0.04, 1.56, 5.00), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 6.4, "pos": Vector3(0.04, 1.54, 4.85), "target": Vector3(0.04, 1.30, -0.25), "fov": 43.0},
		{"t": 10.0, "pos": Vector3(0.0, 1.50, 4.55), "target": Vector3(0.0, 1.22, -0.30), "fov": 42.0},
	]
	var sh := Vector3.ZERO
	if t < 0.25:
		sh = Vector3(sin(t * 95.0) * 0.03, cos(t * 88.0) * 0.02, 0)
	shot_cam(t, shots, sh)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
