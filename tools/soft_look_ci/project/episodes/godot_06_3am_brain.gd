extends "res://kit/kit.gd"
# godot_06_3am_brain: "3 AM Brain Presents"
# Opens at 0.0s with Milo desperately trying to sleep at 2:59 AM -> 3:00 AM spotlight POP!
# 3 AM Brain pops up with a glowing clicker & holographic slide deck:
# Slide 1/47: 2019: SAID "YOU TOO" TO THE WAITER -> Milo's eyes snap wide open!
# Slide 2/47: WAVED BACK AT SOMEONE WAVING BEHIND YOU (3:34 AM)
# Slide 3/47: VOICE CRACKED IN 7TH GRADE PRESENTATION (4:12 AM, AUTOPLAY: ON, 44 SLIDES LEFT)
# Ends on silent thousand-yard-stare visual escalation. Zero dialogue.

const MiloRig := preload("res://kit/milo.gd")
const BrainRig := preload("res://kit/brain_gremlin.gd")
const TOTAL := 10.0
var frame := 0

var milo: Node3D
var brain: Node3D
var blanket: Node3D
var clock_lbl: Label3D
var spot_light: OmniLight3D
var moon_shaft: MeshInstance3D

# 2D HUD Holographic Slide Card
var slide_root: Panel
var slide_badge: Label
var slide_count: Label
var slide_title: Label
var slide_sub: Label

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.03, 0.04, 0.08), Color(0.28, 0.34, 0.56), 0.32, 0.96)
	build_light_rig(
		Color(0.55, 0.66, 0.98), 0.62, Vector3(-34, -36, 0),
		Color(0.45, 0.62, 1.0), 0.65, Vector3(-18, 148, 0),
		Color(0.32, 0.36, 0.58), 0.25
	)
	build_bedroom()
	build_series_tag("DDD // MILO", Color(0.92, 0.94, 1.0, 0.55))
	build_slide_hud()
	make_camera()
	update_scene(0.0)

func build_bedroom() -> void:
	# Walls & floor
	box(Vector3(10, 6.5, 0.12), Color(0.14, 0.16, 0.26), Vector3(0, 3.0, -1.75))
	box(Vector3(10, 0.12, 8), Color(0.18, 0.14, 0.13), Vector3(0, -0.06, 0))
	box(Vector3(10, 0.12, 0.04), Color(0.22, 0.23, 0.32), Vector3(0, 0.06, -1.68))

	# Window with blinds & moonlight on back-left
	box(Vector3(1.15, 1.55, 0.07), Color(0.09, 0.10, 0.14), Vector3(-0.98, 2.28, -1.68))
	box(Vector3(1.00, 1.40, 0.02), Color(0.08, 0.12, 0.28), Vector3(-0.98, 2.28, -1.64), null, glow_mat(Color(0.11, 0.17, 0.38), 0.7))
	sph(0.14, Color(0.92, 0.95, 1.0), Vector3(-0.76, 2.66, -1.62), null, Vector3(1, 1, 0.1), glow_mat(Color(0.94, 0.96, 1.0), 1.4))
	# Horizontal window blinds
	for i in 5:
		box(Vector3(1.00, 0.045, 0.03), Color(0.18, 0.20, 0.28), Vector3(-0.98, 2.86 - i * 0.14, -1.61))
	moon_shaft = box(Vector3(1.2, 1.8, 0.01), Color(0.45, 0.58, 0.95, 0.10), Vector3(-0.4, 1.35, -1.67), null, unshaded(Color(0.48, 0.62, 1.0, 0.08)))

	# Bed frame, headboard, mattress, plush pillow
	box(Vector3(2.25, 1.25, 0.12), Color(0.28, 0.19, 0.14), Vector3(-0.22, 0.65, -1.08))
	box(Vector3(2.25, 0.38, 1.95), Color(0.32, 0.22, 0.16), Vector3(-0.22, 0.19, -0.10))
	box(Vector3(2.15, 0.22, 1.88), Color(0.80, 0.82, 0.88), Vector3(-0.22, 0.49, -0.10))
	sph(0.48, Color(0.90, 0.91, 0.95), Vector3(-0.22, 0.84, -0.78), null, Vector3(1.42, 0.52, 0.48), fabric(Color(0.90, 0.91, 0.95)))

	# Milo tucked in bed
	milo = MiloRig.new()
	milo.position = Vector3(-0.22, 0.36, -0.34)
	add_child(milo)
	milo.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), false, false, 1.08)

	# Cozy duvet blanket covering Milo's lower torso
	blanket = Node3D.new()
	add_child(blanket)
	sph(0.88, Color(0.30, 0.36, 0.56), Vector3(-0.22, 0.54, 0.36), blanket, Vector3(1.24, 0.36, 0.72), fabric(Color(0.30, 0.36, 0.56)))
	box(Vector3(1.52, 0.08, 0.34), Color(0.40, 0.46, 0.68), Vector3(-0.26, 0.80, 0.18), blanket, fabric(Color(0.40, 0.46, 0.68)))

	# Nightstand on right with digital alarm clock & lamp
	box(Vector3(0.86, 0.68, 0.58), Color(0.28, 0.19, 0.14), Vector3(0.92, 0.34, -0.46))
	box(Vector3(0.76, 0.20, 0.04), Color(0.23, 0.15, 0.11), Vector3(0.92, 0.46, -0.16))
	sph(0.03, Color(0.82, 0.74, 0.55), Vector3(0.92, 0.46, -0.13))
	# Alarm clock
	var clk := Node3D.new(); clk.position = Vector3(0.90, 0.72, -0.32); clk.rotation_degrees.y = -14.0; add_child(clk)
	box(Vector3(0.56, 0.30, 0.20), Color(0.14, 0.14, 0.18), Vector3(0, 0.15, 0), clk, gloss(Color(0.14, 0.14, 0.18), 0.28))
	box(Vector3(0.48, 0.22, 0.02), Color(0.04, 0.04, 0.06), Vector3(0, 0.15, 0.105), clk, unshaded(Color(0.04, 0.04, 0.06)))
	clock_lbl = label3d("2:59", 96, Color(1.0, 0.28, 0.28), Vector3(0, 0.15, 0.12), clk, font_black)
	# Unlit bedside lamp behind clock
	cyl(0.09, 0.06, Color(0.75, 0.66, 0.48), Vector3(1.12, 0.71, -0.62))
	cyl(0.022, 0.32, Color(0.75, 0.66, 0.48), Vector3(1.12, 0.87, -0.62))
	var shade := CylinderMesh.new(); shade.top_radius = 0.12; shade.bottom_radius = 0.20; shade.height = 0.26
	mi(shade, fabric(Color(0.72, 0.68, 0.60)), Vector3(1.12, 1.08, -0.62))

	# 3 AM Brain gremlin (starts hidden below bed edge, pops up at 0.65s!)
	brain = BrainRig.new()
	brain.position = Vector3(0.62, 1.55, 0.08)
	add_child(brain)
	brain.build(0.95)
	brain.visible = false

	# Dramatic neon-pink spotlight that slams on when 3 AM Brain arrives
	spot_light = omni(Color(1.0, 0.35, 0.78), 0.0, 6.0, Vector3(0.3, 2.2, 1.2), false)

func build_slide_hud() -> void:
	slide_root = Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.05, 0.14, 0.94)
	sb.border_color = Color(1.0, 0.34, 0.74, 0.95)
	sb.set_border_width_all(6)
	sb.set_corner_radius_all(28)
	sb.shadow_color = Color(1.0, 0.24, 0.70, 0.35)
	sb.shadow_size = 24
	slide_root.add_theme_stylebox_override("panel", sb)
	slide_root.size = Vector2(936, 360)
	slide_root.position = Vector2(72, 185)
	slide_root.pivot_offset = Vector2(468, 180)
	ui.add_child(slide_root)

	# Header bar inside slide
	rrect(Vector2(936, 74), Color(0.96, 0.28, 0.68, 0.22), Vector2(0, 0), 22, slide_root)
	slide_badge = mk_label("3 AM BRAIN PRESENTS", 34, Color(1.0, 0.52, 0.84), Vector2(34, 15), font_black)
	slide_root.add_child(slide_badge)
	slide_count = mk_label("SLIDE 1 OF 47", 32, Color(0.42, 0.96, 1.0), Vector2(640, 17), font_black)
	slide_root.add_child(slide_count)

	slide_title = mk_label("2019: SAID 'YOU TOO'
TO THE WAITER", 56, Color(0.98, 0.98, 1.0), Vector2(36, 102), font_black)
	slide_title.size = Vector2(864, 175)
	slide_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	slide_title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	slide_root.add_child(slide_title)

	slide_sub = mk_label("", 30, Color(1.0, 0.88, 0.36), Vector2(36, 290), font_bold)
	slide_sub.size = Vector2(864, 48)
	slide_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	slide_root.add_child(slide_sub)
	slide_root.visible = false

func update_scene(t: float) -> void:
	update_series_tag(t)
	var m := milo
	var br := brain

	# Clock progression
	if t < 0.65:
		clock_lbl.text = "2:59"
	elif t < 3.75:
		clock_lbl.text = "3:00"
	elif t < 6.45:
		clock_lbl.text = "3:34"
	else:
		clock_lbl.text = "4:12"

	# 3 AM Brain pop-in at 0.65s
	var pop_u := seg(t, 0.65, 1.02)
	br.visible = t >= 0.65
	if br.visible:
		var sc := back_out(pop_u, 2.0)
		br.scale = Vector3.ONE * 0.95 * maxf(0.01, sc)
		br.position = Vector3(0.60, lerpf(0.85, 1.56, ease_out(pop_u)), 0.14)
		br.rotation_degrees.y = -22.0 + sin(t * 2.2) * 8.0
		var click_p := 0.0
		for ct in [0.95, 3.75, 6.45]:
			if t >= ct and t < ct + 0.25:
				click_p = sin(seg(t, ct, ct + 0.25) * PI)
		br.animate(t, click_p)
		spot_light.light_energy = lerpf(0.0, 2.2, ease_out(pop_u))
	else:
		spot_light.light_energy = 0.0

	# Slide HUD progression
	if t < 0.95:
		slide_root.visible = false
	else:
		slide_root.visible = true
		var pop_s := 1.0
		if t < 3.75:
			pop_s = back_out(seg(t, 0.95, 1.25), 1.8)
			slide_count.text = "SLIDE 1 OF 47"
			slide_title.text = "2019: SAID 'YOU TOO'\nTO THE WAITER"
			slide_sub.text = ""
		elif t < 6.45:
			pop_s = 0.92 + 0.08 * back_out(seg(t, 3.75, 4.02), 2.2)
			slide_count.text = "SLIDE 2 OF 47"
			slide_title.text = "WAVED BACK AT SOMEONE\nWAVING BEHIND YOU"
			slide_sub.text = ""
		else:
			pop_s = 0.92 + 0.08 * back_out(seg(t, 6.45, 6.72), 2.2)
			slide_count.text = "SLIDE 3 OF 47"
			slide_title.text = "VOICE CRACKED IN\n7TH GRADE PRESENTATION"
			slide_sub.text = "AUTOPLAY: ON   •   44 SLIDES LEFT"
		slide_root.scale = Vector2.ONE * maxf(0.01, pop_s)

	# Milo animation & expression
	m.breathe(t, 0.018 if t < 1.25 else 0.008, 1.6 if t < 1.25 else 3.2)
	if t < 1.25:
		m.set_expression("sleep")
		m.set_head_rot(Vector3(10, -4, -6))
		m.set_arms(Vector3(-15, 0, 12), Vector3(-15, 0, -12))
	elif t < 3.75:
		var jolt := ease_out(seg(t, 1.25, 1.48))
		m.set_expression("shock")
		m.look(0.18, 0.25, 0.50)
		m.set_head_rot(Vector3(lerpf(10, -6, jolt), lerpf(-4, 6, jolt), 0))
		# Hands shoot up clutching the blanket up to chin
		m.set_arms(Vector3(lerpf(-15, -72, jolt), 12, 18), Vector3(lerpf(-15, -72, jolt), -12, -18), Vector3(-40 * jolt, 0, 0), Vector3(-40 * jolt, 0, 0))
		blanket.position.y = 0.14 * jolt
	elif t < 6.45:
		m.set_expression("panic")
		m.look(0.12, 0.18, 0.46)
		var sh := sin(t * 28.0) * 1.4
		m.set_head_rot(Vector3(-4, 4 + sh, 0))
		m.set_arms(Vector3(-76, 14, 18), Vector3(-76, -14, -18), Vector3(-44, 0, 0), Vector3(-44, 0, 0))
		blanket.position.y = 0.16
	else:
		# Thousand-yard dead-inside stare into the camera (silent escalation)
		m.set_lids(0.0, 0.0)
		m.set_brows(0.75, 0.75, 18.0, -18.0)
		m.set_mouth("flat")
		m.look(0.0, 0.02, 0.42)
		m.set_head_rot(Vector3(-2, 0, 0))
		m.set_arms(Vector3(-78, 15, 18), Vector3(-78, -15, -18), Vector3(-48, 0, 0), Vector3(-48, 0, 0))
		blanket.position.y = 0.18

	# Camera: medium bedroom frame -> gentle push-in on Milo & Brain -> tight silent-stare zoom
	var shots := [
		{"t": 0.0, "pos": Vector3(0.18, 1.55, 5.9), "target": Vector3(0.16, 1.25, -0.35), "fov": 44.0},
		{"t": 0.65, "pos": Vector3(0.18, 1.55, 5.8), "target": Vector3(0.16, 1.25, -0.35), "fov": 44.0},
		{"t": 3.75, "pos": Vector3(0.14, 1.52, 5.4), "target": Vector3(0.14, 1.28, -0.35), "fov": 43.0},
		{"t": 6.45, "pos": Vector3(0.04, 1.48, 4.75), "target": Vector3(0.02, 1.26, -0.35), "fov": 41.0},
		{"t": 10.0, "pos": Vector3(-0.08, 1.42, 4.15), "target": Vector3(-0.10, 1.24, -0.35), "fov": 39.0},
	]
	var shake := Vector3.ZERO
	if t >= 0.65 and t < 0.88:
		shake = Vector3(sin(t * 95.0) * 0.035, cos(t * 82.0) * 0.025, 0)
	shot_cam(t, shots, shake)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
