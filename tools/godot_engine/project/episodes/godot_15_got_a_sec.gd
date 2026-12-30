extends "res://kit/kit.gd"
# godot_15_got_a_sec: work story. "Got a sec?" at 4:59 PM.
# 0.0s opens mid-pain: 4:59 PM, Milo in his coat with his bag, laptop shut, chat popup "BOSS: Got a sec?".
# 1.7s he sits back down and opens the laptop. 3.0-6.6s the clock runs 5:38 -> 7:26 while the boss types "..."
# 6.6s-10s the boss finally writes "nvm, figured it out". Night outside. Milo slowly turns to camera.

const MiloRig := preload("res://kit/milo.gd")
const TOTAL := 10.0
var frame := 0

var milo: Node3D
var laptop_lid: Node3D
var wall_clock_lbl: Label3D
var window_glass: MeshInstance3D
var lamp_light: OmniLight3D
var coat: Node3D
var bag: Node3D
var cups: Node3D

var banner: Panel
var banner_lbl: Label
var chat: Panel
var chat_sb: StyleBoxFlat
var chat_from: Label
var chat_msg: Label
var typing_dots: Array = []

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.08, 0.09, 0.14), Color(0.55, 0.56, 0.65), 0.45, 0.96)
	build_light_rig(
		Color(1.0, 0.86, 0.70), 1.2, Vector3(-38, -32, 0),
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
	window_glass = box(Vector3(0.98, 1.30, 0.02), Color(0.98, 0.62, 0.36), Vector3(-0.95, 2.25, -1.54), null, glow_mat(Color(0.98, 0.62, 0.36), 0.95))
	box(Vector3(0.035, 1.30, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51))
	box(Vector3(0.98, 0.035, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51))

	var wclk := Node3D.new(); wclk.position = Vector3(0.38, 2.25, -1.55); add_child(wclk)
	box(Vector3(1.15, 0.56, 0.10), Color(0.11, 0.11, 0.15), Vector3.ZERO, wclk, gloss(Color(0.11, 0.11, 0.15), 0.25))
	box(Vector3(1.03, 0.44, 0.02), Color(0.04, 0.05, 0.07), Vector3(0, 0, 0.055), wclk, unshaded(Color(0.04, 0.05, 0.07)))
	wall_clock_lbl = label3d("4:59", 155, Color(1.0, 0.62, 0.36), Vector3(0, 0.01, 0.075), wclk, font_black)

	box(Vector3(0.76, 0.85, 0.10), Color(0.16, 0.17, 0.22), Vector3(-0.04, 0.96, -0.78))
	milo = MiloRig.new()
	milo.position = Vector3(-0.04, 0.52, -0.44)
	add_child(milo)
	milo.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), false, false, 1.05)

	# Coat collar over the hoodie (leaving for the day) - a warm scarf-like band
	coat = Node3D.new()
	milo.add_child(coat)
	var scarf := torus(0.20, 0.29, Color(0.62, 0.22, 0.18), Vector3(0, 0.50, 0.0), coat)
	scarf.material_override = fabric(Color(0.62, 0.22, 0.18))

	# Desk
	box(Vector3(2.45, 0.10, 0.96), Color(0.44, 0.30, 0.20), Vector3(0, 0.78, 0.15))
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(-1.12, 0.38, 0.15))
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(1.12, 0.38, 0.15))

	var lap := Node3D.new(); lap.position = Vector3(-0.04, 0.84, 0.08); add_child(lap)
	box(Vector3(0.68, 0.03, 0.44), Color(0.76, 0.78, 0.82), Vector3.ZERO, lap, gloss(Color(0.76, 0.78, 0.82), 0.30))
	box(Vector3(0.58, 0.01, 0.26), Color(0.18, 0.19, 0.23), Vector3(0, 0.016, 0.03), lap)
	laptop_lid = Node3D.new(); laptop_lid.position = Vector3(0, 0.015, -0.21); lap.add_child(laptop_lid)
	box(Vector3(0.68, 0.44, 0.024), Color(0.74, 0.76, 0.80), Vector3(0, 0.22, 0), laptop_lid, gloss(Color(0.74, 0.76, 0.80), 0.30))
	sph(0.042, Color(0.95, 0.96, 1.0), Vector3(0, 0.22, -0.014), laptop_lid, Vector3(1, 1, 0.2), glow_mat(Color(0.95, 0.96, 1.0), 1.1))
	box(Vector3(0.62, 0.38, 0.01), Color(0.88, 0.94, 1.0), Vector3(0, 0.22, 0.014), laptop_lid, glow_mat(Color(0.88, 0.94, 1.0), 1.2))

	# Work bag on the right end of the desk (packed to leave)
	bag = Node3D.new(); bag.position = Vector3(0.86, 0.83, 0.22); add_child(bag)
	box(Vector3(0.46, 0.34, 0.18), Color(0.30, 0.20, 0.13), Vector3(0, 0.17, 0), bag, clay(Color(0.30, 0.20, 0.13), 0.6))
	var handle := torus(0.07, 0.09, Color(0.20, 0.13, 0.08), Vector3(0, 0.36, 0), bag)
	handle.material_override = clay(Color(0.20, 0.13, 0.08), 0.6)
	box(Vector3(0.47, 0.12, 0.19), Color(0.36, 0.24, 0.15), Vector3(0, 0.27, 0.005), bag, clay(Color(0.36, 0.24, 0.15), 0.6))

	# Cold coffee cups that pile up on the left as the evening goes on
	cups = Node3D.new(); add_child(cups)
	for i in 3:
		var c := Node3D.new(); c.position = Vector3(-0.86 + i * 0.0, 0.83 + i * 0.0, 0.30 - i * 0.0); cups.add_child(c)
		c.position = Vector3(-0.62 - i * 0.17, 0.83, 0.34 - i * 0.12)
		cyl(0.07, 0.15, Color(0.92, 0.90, 0.86), Vector3(0, 0.075, 0), c, gloss(Color(0.92, 0.90, 0.86), 0.3))
		cyl(0.06, 0.01, Color(0.20, 0.12, 0.07), Vector3(0, 0.15, 0), c)
		c.visible = false

	cyl(0.11, 0.04, Color(0.78, 0.64, 0.36), Vector3(-0.82, 0.85, -0.12), null, gloss(Color(0.78, 0.64, 0.36), 0.3))
	cyl(0.024, 0.56, Color(0.78, 0.64, 0.36), Vector3(-0.82, 1.12, -0.12))
	var lshade := CylinderMesh.new(); lshade.top_radius = 0.08; lshade.bottom_radius = 0.18; lshade.height = 0.20
	mi(lshade, gloss(Color(0.20, 0.36, 0.32), 0.3), Vector3(-0.72, 1.40, -0.12)).rotation_degrees.z = -24.0
	lamp_light = omni(Color(1.0, 0.82, 0.52), 1.5, 4.5, Vector3(-0.62, 1.32, 0.0), false)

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
	var b := _panel(Vector2(880, 120), Vector2(100, 150), Color(0.07, 0.08, 0.12, 0.90), Color(1.0, 0.66, 0.36, 0.9), 22)
	banner = b[0]
	banner_lbl = mk_label("4:59 PM.  LEAVING ON TIME.", 50, Color(0.98, 0.98, 1.0), Vector2(0, 0), font_black)
	banner_lbl.size = Vector2(880, 120)
	banner_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	banner.add_child(banner_lbl)

	var c := _panel(Vector2(800, 210), Vector2(140, 300), Color(0.10, 0.11, 0.16, 0.95), Color(0.45, 0.78, 1.0, 0.9), 30)
	chat = c[0]
	chat_sb = c[1]
	chat_from = mk_label("BOSS", 32, Color(0.55, 0.82, 1.0), Vector2(44, 22), font_bold)
	chat.add_child(chat_from)
	chat_msg = mk_label("Got a sec?", 78, Color(0.98, 0.99, 1.0), Vector2(44, 72), font_black)
	chat.add_child(chat_msg)
	for i in 3:
		var d := Panel.new()
		var ds := StyleBoxFlat.new(); ds.bg_color = Color(0.75, 0.78, 0.86); ds.set_corner_radius_all(16)
		d.add_theme_stylebox_override("panel", ds)
		d.size = Vector2(32, 32)
		d.position = Vector2(60 + i * 52, 104)
		chat.add_child(d)
		typing_dots.append(d)

func set_window_sky(col: Color, energy: float) -> void:
	var m := window_glass.material_override as StandardMaterial3D
	m.albedo_color = col
	m.emission = col
	m.emission_energy_multiplier = energy

func dots(on: bool, t: float) -> void:
	for i in 3:
		var d: Panel = typing_dots[i]
		d.visible = on
		var ph := sin(t * 7.0 - i * 0.9)
		d.modulate.a = 0.35 + 0.65 * maxf(0.0, ph)

func update_scene(t: float) -> void:
	update_series_tag(t)
	var key: DirectionalLight3D = lights["key"]
	milo.breathe(t, 0.014, 1.8)
	chat_msg.visible = true

	if t < 1.7:
		# Beat 1: 4:59 PM, coat on, bag packed, laptop shut, "Got a sec?"
		wall_clock_lbl.text = "4:59"
		wall_clock_lbl.modulate = Color(1.0, 0.62, 0.36)
		banner_lbl.text = "4:59 PM.  LEAVING ON TIME."
		laptop_lid.rotation_degrees.x = 90.0
		coat.visible = true
		chat_from.text = "BOSS"
		chat_msg.text = "Got a sec?"
		dots(false, t)
		chat.scale = Vector2.ONE * (1.0 + 0.08 * spring(t, 0.05, 16.0, 8.0))
		milo.set_expression("deadpan")
		milo.look(0.6, -0.2, 1.0)
		milo.set_head_rot(Vector3(4, 10, 0))
		milo.set_arms(Vector3(-20, 8, 12), Vector3(-70, -20, -30), Vector3(-20, 0, 0), Vector3(-60, 0, 0))
		set_window_sky(Color(0.98, 0.62, 0.36), 0.95)
		key.light_color = Color(1.0, 0.86, 0.70); key.light_energy = 1.2
	elif t < 6.6:
		# Beat 2: sits back down, opens laptop, boss keeps typing for hours
		coat.visible = t < 2.3
		var op := ease_io(seg(t, 1.8, 2.4))
		laptop_lid.rotation_degrees.x = lerpf(90.0, 16.0, op)
		banner_lbl.text = "BOSS IS TYPING..."
		chat_from.text = "BOSS  •  TYPING"
		chat_msg.visible = false
		dots(true, t)
		chat.scale = Vector2.ONE
		var clocks := [[3.0, "5:38"], [4.2, "6:12"], [5.4, "6:51"]]
		wall_clock_lbl.text = "5:02"
		for ck in clocks:
			if t >= ck[0]:
				wall_clock_lbl.text = ck[1]
		wall_clock_lbl.modulate = Color(1.0, 0.62, 0.36) if t < 4.2 else Color(1.0, 0.40, 0.36)
		var dusk := ease_io(seg(t, 1.7, 6.6))
		set_window_sky(Color(0.98, 0.62, 0.36).lerp(Color(0.06, 0.08, 0.18), dusk), lerpf(0.95, 0.4, dusk))
		key.light_energy = lerpf(1.2, 0.55, dusk)
		lamp_light.light_energy = lerpf(1.2, 1.9, dusk)
		var kids := cups.get_children()
		for i in kids.size():
			kids[i].visible = t >= 3.2 + i * 1.2
		milo.set_expression("deadpan")
		var slump := ease_io(seg(t, 3.0, 6.4))
		milo.look(0.0, -0.3, 1.0)
		milo.set_head_rot(Vector3(10 + 10 * slump, 0, 4 * slump))
		milo.set_lids(0.42 + 0.25 * slump, 0.30 + 0.3 * slump)
		milo.set_arms(Vector3(-48, 12, 8), Vector3(-48, -12, -8), Vector3(-35, 0, 0), Vector3(-35, 0, 0))
	else:
		# Beat 3: 7:26 PM. "nvm, figured it out". Milo turns to camera.
		coat.visible = false
		laptop_lid.rotation_degrees.x = 16.0
		wall_clock_lbl.text = "7:26"
		wall_clock_lbl.modulate = Color(1.0, 0.40, 0.36)
		banner_lbl.text = "2 HOURS 27 MINUTES LATER"
		chat_from.text = "BOSS"
		chat_msg.text = "nvm, figured it out"
		chat_msg.add_theme_font_size_override("font_size", 66)
		dots(false, t)
		chat.scale = Vector2.ONE * (1.0 + 0.09 * spring(t, 6.65, 16.0, 8.0))
		for c in cups.get_children():
			c.visible = true
		set_window_sky(Color(0.06, 0.08, 0.18), 0.4)
		key.light_energy = 0.55
		lamp_light.light_energy = 1.9
		milo.set_expression("defeated")
		var turn := ease_io(seg(t, 7.3, 8.3))
		milo.set_head_rot(Vector3(8 - 6 * turn, 0, 0))
		milo.look(0.0, -0.1 * (1.0 - turn), 0.9)
		milo.set_arms(Vector3(-30, 10, 10), Vector3(-30, -10, -10), Vector3(-20, 0, 0), Vector3(-20, 0, 0))

	var shots := [
		{"t": 0.0, "pos": Vector3(0.04, 1.58, 5.15), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 1.7, "pos": Vector3(0.04, 1.56, 5.00), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 6.6, "pos": Vector3(0.04, 1.54, 4.80), "target": Vector3(0.04, 1.32, -0.25), "fov": 43.0},
		{"t": 10.0, "pos": Vector3(0.0, 1.46, 4.25), "target": Vector3(0.0, 1.26, -0.30), "fov": 41.0},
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
