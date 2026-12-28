extends "res://kit/kit.gd"
# godot_07_top_of_hour: "I'll Start at 3:00"
# Opens at 0.0s with Milo at his desk staring at a blank laptop, wall clock 2:59 PM ("STARTING AT 3:00 SHARP").
# Clock ticks to 3:01 PM -> Milo deadpan-closes laptop ("MISSED IT. 4:00 IT IS.")
# Fast jump-cuts: 4:01 PM ("5:00 FOR SURE.") -> 6:01 PM dusk ("7:00. LOCKED IN.") -> 11:01 PM dark night
# Hard cut at 7.1s: lamp clicks OFF, Milo in bed scrolling phone in dark, phone glows "6:00 AM — FRESH START".
# Ends on silent visual escalation.

const MiloRig := preload("res://kit/milo.gd")
const TOTAL := 10.0
var frame := 0

var desk_scene: Node3D
var bed_scene: Node3D
var milo_desk: Node3D
var milo_bed: Node3D
var laptop_lid: Node3D
var phone_desk: Node3D
var wall_clock_lbl: Label3D
var window_glass: MeshInstance3D
var lamp_light: OmniLight3D
var phone_glow: OmniLight3D
var caption_panel: Panel
var caption_lbl: Label
var bed_alarm_panel: Panel

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.08, 0.09, 0.14), Color(0.55, 0.56, 0.65), 0.45, 0.96)
	build_light_rig(
		Color(1.0, 0.92, 0.80), 1.15, Vector3(-38, -32, 0),
		Color(0.62, 0.76, 1.0), 0.75, Vector3(-18, 148, 0),
		Color(0.95, 0.82, 0.70), 0.32
	)
	build_desk_set()
	build_bed_set()
	build_series_tag("DDD // MILO", Color(0.95, 0.95, 0.98, 0.55))
	build_hud()
	make_camera()
	update_scene(0.0)

func build_desk_set() -> void:
	desk_scene = Node3D.new()
	add_child(desk_scene)

	# Room walls & floor
	box(Vector3(10, 6.5, 0.12), Color(0.24, 0.25, 0.32), Vector3(0, 3.0, -1.65), desk_scene)
	box(Vector3(10, 0.12, 8), Color(0.22, 0.17, 0.14), Vector3(0, -0.06, 0), desk_scene)

	# Window on back-left (sky color shifts afternoon -> dusk -> night)
	box(Vector3(1.12, 1.45, 0.06), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.58), desk_scene)
	window_glass = box(Vector3(0.98, 1.30, 0.02), Color(0.52, 0.76, 0.98), Vector3(-0.95, 2.25, -1.54), desk_scene, glow_mat(Color(0.52, 0.76, 0.98), 0.95))
	box(Vector3(0.035, 1.30, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51), desk_scene)
	box(Vector3(0.98, 0.035, 0.03), Color(0.14, 0.13, 0.16), Vector3(-0.95, 2.25, -1.51), desk_scene)

	# Large crisp digital wall clock centered-right above desk
	var wclk := Node3D.new(); wclk.position = Vector3(0.38, 2.25, -1.55); desk_scene.add_child(wclk)
	box(Vector3(1.15, 0.56, 0.10), Color(0.11, 0.11, 0.15), Vector3.ZERO, wclk, gloss(Color(0.11, 0.11, 0.15), 0.25))
	box(Vector3(1.03, 0.44, 0.02), Color(0.04, 0.05, 0.07), Vector3(0, 0, 0.055), wclk, unshaded(Color(0.04, 0.05, 0.07)))
	wall_clock_lbl = label3d("2:59", 155, Color(0.36, 0.96, 0.76), Vector3(0, 0.01, 0.075), wclk, font_black)

	# Chair & Milo seated behind desk
	box(Vector3(0.76, 0.85, 0.10), Color(0.16, 0.17, 0.22), Vector3(-0.04, 0.96, -0.78), desk_scene)
	milo_desk = MiloRig.new()
	milo_desk.position = Vector3(-0.04, 0.52, -0.44)
	desk_scene.add_child(milo_desk)
	milo_desk.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), false, false, 1.05)

	# Phone held by Milo at 4:01+
	phone_desk = Node3D.new()
	phone_desk.position = Vector3(0, -0.02, 0.10)
	milo_desk.hand_r.add_child(phone_desk)
	box(Vector3(0.14, 0.26, 0.025), Color(0.10, 0.10, 0.13), Vector3.ZERO, phone_desk, gloss(Color(0.10, 0.10, 0.13), 0.2))
	box(Vector3(0.12, 0.22, 0.01), Color(0.45, 0.72, 1.0), Vector3(0, 0, 0.015), phone_desk, glow_mat(Color(0.45, 0.72, 1.0), 1.4))
	phone_desk.visible = false

	# Wooden Desk in foreground
	box(Vector3(2.45, 0.10, 0.96), Color(0.44, 0.30, 0.20), Vector3(0, 0.78, 0.15), desk_scene)
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(-1.12, 0.38, 0.15), desk_scene)
	box(Vector3(0.10, 0.76, 0.86), Color(0.32, 0.22, 0.15), Vector3(1.12, 0.38, 0.15), desk_scene)

	# Silver Laptop (base + hinged lid that Milo slaps shut!)
	var lap := Node3D.new(); lap.position = Vector3(-0.04, 0.84, 0.08); desk_scene.add_child(lap)
	box(Vector3(0.68, 0.03, 0.44), Color(0.76, 0.78, 0.82), Vector3.ZERO, lap, gloss(Color(0.76, 0.78, 0.82), 0.30))
	box(Vector3(0.58, 0.01, 0.26), Color(0.18, 0.19, 0.23), Vector3(0, 0.016, 0.03), lap)
	laptop_lid = Node3D.new(); laptop_lid.position = Vector3(0, 0.015, -0.21); lap.add_child(laptop_lid)
	box(Vector3(0.68, 0.44, 0.024), Color(0.74, 0.76, 0.80), Vector3(0, 0.22, 0), laptop_lid, gloss(Color(0.74, 0.76, 0.80), 0.30))
	# Glowing logo on back of lid facing camera
	sph(0.042, Color(0.95, 0.96, 1.0), Vector3(0, 0.22, -0.014), laptop_lid, Vector3(1, 1, 0.2), glow_mat(Color(0.95, 0.96, 1.0), 1.1))
	# Screen glow on inside of lid
	box(Vector3(0.62, 0.38, 0.01), Color(0.88, 0.94, 1.0), Vector3(0, 0.22, 0.014), laptop_lid, glow_mat(Color(0.88, 0.94, 1.0), 1.2))

	# Coffee mug on right
	cyl(0.085, 0.18, Color(0.92, 0.88, 0.80), Vector3(0.68, 0.92, 0.20), desk_scene, gloss(Color(0.92, 0.88, 0.80), 0.28))
	cyl(0.072, 0.02, Color(0.22, 0.13, 0.08), Vector3(0.68, 1.005, 0.20), desk_scene)

	# Desk lamp on left
	cyl(0.11, 0.04, Color(0.78, 0.64, 0.36), Vector3(-0.82, 0.85, 0.12), desk_scene, gloss(Color(0.78, 0.64, 0.36), 0.3))
	cyl(0.024, 0.56, Color(0.78, 0.64, 0.36), Vector3(-0.82, 1.12, 0.12), desk_scene)
	var lshade := CylinderMesh.new(); lshade.top_radius = 0.08; lshade.bottom_radius = 0.18; lshade.height = 0.20
	mi(lshade, gloss(Color(0.20, 0.36, 0.32), 0.3), Vector3(-0.72, 1.40, 0.12), desk_scene).rotation_degrees.z = -24.0
	lamp_light = omni(Color(1.0, 0.82, 0.52), 1.5, 4.5, Vector3(-0.62, 1.32, 0.18), false)

func build_bed_set() -> void:
	bed_scene = Node3D.new()
	add_child(bed_scene)
	# Dark bedroom for 7.1s-10.0s silent escalation
	box(Vector3(10, 6.5, 0.12), Color(0.08, 0.09, 0.15), Vector3(0, 3.0, -1.75), bed_scene)
	box(Vector3(10, 0.12, 8), Color(0.12, 0.10, 0.10), Vector3(0, -0.06, 0), bed_scene)
	# Bed + pillow + duvet
	box(Vector3(2.2, 1.15, 0.12), Color(0.20, 0.14, 0.11), Vector3(0, 0.60, -1.05), bed_scene)
	box(Vector3(2.2, 0.38, 1.9), Color(0.22, 0.16, 0.12), Vector3(0, 0.19, -0.10), bed_scene)
	sph(0.48, Color(0.75, 0.78, 0.86), Vector3(0, 0.82, -0.76), bed_scene, Vector3(1.42, 0.52, 0.48), fabric(Color(0.75, 0.78, 0.86)))

	milo_bed = MiloRig.new()
	milo_bed.position = Vector3(0.0, 0.36, -0.34)
	bed_scene.add_child(milo_bed)
	milo_bed.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), false, false, 1.08)

	# Glowing phone held in front of Milo's chest (angled slightly with metallic back + camera lenses)
	var ph := Node3D.new(); ph.position = Vector3(0.04, 0.84, 0.42); ph.rotation_degrees = Vector3(-24.0, -14.0, 4.0); bed_scene.add_child(ph)
	box(Vector3(0.22, 0.38, 0.026), Color(0.28, 0.31, 0.38), Vector3.ZERO, ph, gloss(Color(0.28, 0.31, 0.38), 0.28))
	box(Vector3(0.08, 0.09, 0.012), Color(0.16, 0.18, 0.22), Vector3(-0.045, 0.11, 0.016), ph, gloss(Color(0.16, 0.18, 0.22), 0.2))
	sph(0.016, Color(0.05, 0.06, 0.08), Vector3(-0.045, 0.132, 0.022), ph, Vector3(1, 1, 0.4))
	sph(0.016, Color(0.05, 0.06, 0.08), Vector3(-0.045, 0.092, 0.022), ph, Vector3(1, 1, 0.4))
	box(Vector3(0.19, 0.34, 0.01), Color(0.48, 0.76, 1.0), Vector3(0, 0, -0.016), ph, glow_mat(Color(0.55, 0.82, 1.0), 1.8))

	# Blanket
	sph(0.88, Color(0.22, 0.26, 0.44), Vector3(0, 0.54, 0.36), bed_scene, Vector3(1.24, 0.36, 0.72), fabric(Color(0.22, 0.26, 0.44)))

	phone_glow = omni(Color(0.45, 0.74, 1.0), 0.0, 3.8, Vector3(0.0, 1.15, 0.28), false)
	bed_scene.visible = false

func build_hud() -> void:
	caption_panel = Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.08, 0.12, 0.90)
	sb.border_color = Color(0.36, 0.96, 0.76, 0.85)
	sb.set_border_width_all(4)
	sb.set_corner_radius_all(22)
	caption_panel.add_theme_stylebox_override("panel", sb)
	caption_panel.size = Vector2(880, 126)
	caption_panel.position = Vector2(100, 175)
	caption_panel.pivot_offset = Vector2(440, 63)
	ui.add_child(caption_panel)

	caption_lbl = mk_label("STARTING AT 3:00 SHARP", 50, Color(0.98, 0.98, 1.0), Vector2(0, 0), font_black)
	caption_lbl.size = Vector2(880, 126)
	caption_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	caption_panel.add_child(caption_lbl)

	# Bed phone alarm overlay for final beat (7.2s-10.0s)
	bed_alarm_panel = Panel.new()
	var sb2 := StyleBoxFlat.new()
	sb2.bg_color = Color(0.06, 0.08, 0.14, 0.92)
	sb2.border_color = Color(0.45, 0.78, 1.0, 0.90)
	sb2.set_border_width_all(4)
	sb2.set_corner_radius_all(26)
	bed_alarm_panel.add_theme_stylebox_override("panel", sb2)
	bed_alarm_panel.size = Vector2(780, 185)
	bed_alarm_panel.position = Vector2(150, 210)
	bed_alarm_panel.pivot_offset = Vector2(390, 92)
	ui.add_child(bed_alarm_panel)

	var l1 := mk_label("ALARM SET", 30, Color(0.55, 0.82, 1.0), Vector2(0, 22), font_bold)
	l1.size = Vector2(780, 42); l1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bed_alarm_panel.add_child(l1)
	var l2 := mk_label("6:00 AM  •  FRESH START", 52, Color(0.98, 0.99, 1.0), Vector2(0, 82), font_black)
	l2.size = Vector2(780, 74); l2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bed_alarm_panel.add_child(l2)
	bed_alarm_panel.visible = false

func set_window_sky(col: Color, energy: float) -> void:
	var m := window_glass.material_override as StandardMaterial3D
	m.albedo_color = col
	m.emission = col
	m.emission_energy_multiplier = energy

func update_scene(t: float) -> void:
	update_series_tag(t)
	var key: DirectionalLight3D = lights["key"]
	var rim: DirectionalLight3D = lights["rim"]

	if t < 7.10:
		desk_scene.visible = true
		bed_scene.visible = false
		phone_glow.light_energy = 0.0
		bed_alarm_panel.visible = false
		milo_desk.breathe(t, 0.014, 1.8)

		if t < 1.65:
			# 2:59 PM — hovering over blank laptop
			wall_clock_lbl.text = "2:59"
			wall_clock_lbl.modulate = Color(0.36, 0.96, 0.76)
			caption_panel.visible = true
			caption_lbl.text = "STARTING AT 3:00 SHARP"
			caption_panel.scale = Vector2.ONE
			laptop_lid.rotation_degrees.x = 18.0
			phone_desk.visible = false
			milo_desk.set_expression("deadpan")
			milo_desk.look(0.0, -0.35, 1.0)
			milo_desk.set_head_rot(Vector3(12, 0, 0))
			milo_desk.set_arms(Vector3(-48, 12, 8), Vector3(-48, -12, -8), Vector3(-35, 0, 0), Vector3(-35, 0, 0))
			set_window_sky(Color(0.50, 0.76, 0.98), 0.95)
			key.light_color = Color(1.0, 0.93, 0.82); key.light_energy = 1.15
			lamp_light.light_energy = 1.2
		elif t < 3.55:
			# 3:01 PM — deadpan slams laptop shut!
			wall_clock_lbl.text = "3:01"
			wall_clock_lbl.modulate = Color(1.0, 0.38, 0.34)
			var cl := ease_in(seg(t, 1.88, 2.12))
			laptop_lid.rotation_degrees.x = lerpf(18.0, 90.0, cl)
			phone_desk.visible = false
			caption_panel.visible = true
			caption_lbl.text = "MISSED IT.  4:00 IT IS." if t >= 2.05 else "STARTING AT 3:00 SHARP"
			caption_panel.scale = Vector2.ONE * (1.0 + 0.06 * spring(t, 2.05, 14.0, 9.0))
			milo_desk.set_expression("deadpan")
			milo_desk.look(0.15, 0.10, 1.0)
			milo_desk.set_head_rot(Vector3(lerpf(12, -4, cl), 4 * cl, 0))
			milo_desk.set_arms(Vector3(lerpf(-48, -15, cl), 10, 14), Vector3(lerpf(-55, -18, cl), -10, -14), Vector3(-20, 0, 0), Vector3(-20, 0, 0))
			set_window_sky(Color(0.50, 0.76, 0.98), 0.95)
			key.light_color = Color(1.0, 0.93, 0.82); key.light_energy = 1.15
			lamp_light.light_energy = 1.2
		elif t < 4.85:
			# 4:01 PM — scrolling phone, laptop shut
			wall_clock_lbl.text = "4:01"
			wall_clock_lbl.modulate = Color(1.0, 0.45, 0.32)
			laptop_lid.rotation_degrees.x = 90.0
			phone_desk.visible = true
			caption_panel.visible = true
			caption_lbl.text = "5:00 FOR SURE."
			caption_panel.scale = Vector2.ONE * (1.0 + 0.06 * spring(t, 3.55, 14.0, 9.0))
			milo_desk.set_expression("deadpan")
			milo_desk.look(0.25, -0.35, 1.0)
			milo_desk.set_head_rot(Vector3(10, -6, -4))
			milo_desk.set_arms(Vector3(-25, 10, 12), Vector3(-62, -18, -10), Vector3(-25, 0, 0), Vector3(-55, 0, 0))
			set_window_sky(Color(0.66, 0.70, 0.88), 0.85)
			key.light_color = Color(1.0, 0.84, 0.68); key.light_energy = 0.95
			lamp_light.light_energy = 1.5
		elif t < 6.10:
			# 6:01 PM — golden dusk, slumped sideways
			wall_clock_lbl.text = "6:01"
			wall_clock_lbl.modulate = Color(1.0, 0.56, 0.28)
			laptop_lid.rotation_degrees.x = 90.0
			phone_desk.visible = false
			caption_panel.visible = true
			caption_lbl.text = "7:00.  LOCKED IN."
			caption_panel.scale = Vector2.ONE * (1.0 + 0.06 * spring(t, 4.85, 14.0, 9.0))
			milo_desk.set_expression("defeated")
			milo_desk.set_head_rot(Vector3(18, 6, 16))
			milo_desk.set_arms(Vector3(-32, 16, 22), Vector3(-28, -16, -22))
			set_window_sky(Color(0.86, 0.44, 0.34), 0.85)
			key.light_color = Color(0.95, 0.58, 0.44); key.light_energy = 0.72
			lamp_light.light_energy = 1.8
		else:
			# 11:01 PM — pitch-black night, staring blankly
			wall_clock_lbl.text = "11:01"
			wall_clock_lbl.modulate = Color(1.0, 0.26, 0.26)
			laptop_lid.rotation_degrees.x = 90.0
			phone_desk.visible = false
			caption_panel.visible = false
			milo_desk.set_expression("deadpan")
			milo_desk.look(0.0, 0.0, 0.88)
			milo_desk.set_head_rot(Vector3(4, 0, -4))
			milo_desk.set_arms(Vector3(-18, 8, 12), Vector3(-18, -8, -12))
			set_window_sky(Color(0.05, 0.07, 0.16), 0.4)
			key.light_color = Color(0.35, 0.45, 0.75); key.light_energy = 0.38
			lamp_light.light_energy = 1.6
	else:
		# 7.10s-10.0s: Hard cut to dark bedroom, phone glow, "6:00 AM • FRESH START"
		desk_scene.visible = false
		bed_scene.visible = true
		caption_panel.visible = false
		bed_alarm_panel.visible = t >= 7.25
		bed_alarm_panel.scale = Vector2.ONE * back_out(seg(t, 7.25, 7.55), 1.6)
		key.light_color = Color(0.24, 0.32, 0.55); key.light_energy = 0.26
		rim.light_energy = 0.45
		lamp_light.light_energy = 0.0
		phone_glow.light_energy = 2.0 + 0.15 * sin(t * 9.0)
		milo_bed.breathe(t, 0.010, 1.5)
		milo_bed.set_expression("deadpan")
		milo_bed.look(0.0, -0.15, 0.92)
		milo_bed.set_head_rot(Vector3(6, 0, 0))
		milo_bed.set_arms(Vector3(-62, 16, 14), Vector3(-62, -16, -14), Vector3(-42, 0, 0), Vector3(-42, 0, 0))

	var shots := [
		{"t": 0.0,  "pos": Vector3(0.04, 1.58, 5.15), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 3.55, "pos": Vector3(0.04, 1.56, 4.95), "target": Vector3(0.04, 1.32, -0.25), "fov": 44.0},
		{"t": 3.56, "pos": Vector3(0.22, 1.56, 4.85), "target": Vector3(0.06, 1.34, -0.25), "fov": 43.0, "cut": true},
		{"t": 4.85, "pos": Vector3(-0.18, 1.54, 4.75), "target": Vector3(0.04, 1.34, -0.25), "fov": 43.0, "cut": true},
		{"t": 6.10, "pos": Vector3(0.04, 1.52, 4.60), "target": Vector3(0.04, 1.32, -0.25), "fov": 42.0, "cut": true},
		{"t": 7.10, "pos": Vector3(0.0, 1.38, 4.40), "target": Vector3(0.0, 1.15, -0.30), "fov": 42.0, "cut": true},
		{"t": 10.0, "pos": Vector3(0.0, 1.34, 3.85), "target": Vector3(0.0, 1.16, -0.30), "fov": 40.0},
	]
	var sh := Vector3.ZERO
	if t >= 2.10 and t < 2.26:
		sh = Vector3(0, sin(t * 90.0) * 0.025, 0)
	shot_cam(t, shots, sh)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
