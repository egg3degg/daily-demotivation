extends "res://kit/kit.gd"
# godot_08_sunday_monday: "Monday 8:42 AM vs. 10 Hours Earlier (Sunday 10:00 PM)"
# Opens at 0.0s DIRECTLY IN THE PAIN: harsh cold daylight "MONDAY 8:42 AM", alarm blaring,
# phone flashing "SNOOZED x9 / MEETING IN 3 MIN", Milo slumped face-down sideways on the floor
# next to a GIANT iced coffee and cobwebbed neon running shoes.
# 1.8s-4.55s: Warm golden flashback "10 HOURS EARLIER • SUNDAY 10:00 PM" — smug confident Milo
# proudly lines up gym shoes, salad, water bottle, and gleaming 6:00 AM alarm ("NO EXCUSES").
# 4.55s-9.8s: Hard smash-cut back to cold Monday 8:42 AM -> "SNOOZED x10 / MEETING STARTED 2 MIN AGO"
# while face-down Milo limply drags the giant iced coffee closer in total silence.

const MiloRig := preload("res://kit/milo.gd")
const TOTAL := 9.8
var frame := 0

var milo_sun: Node3D
var milo_mon: Node3D
var shoes_group: Node3D
var cobweb_group: Node3D
var iced_coffee: Node3D
var donut_box: Node3D
var sale_tag: Node3D
var phone_alert_sb: StyleBoxFlat
var clock_lbl: Label3D
var window_glass: MeshInstance3D
var sun_lamp: OmniLight3D

# 2D HUD
var time_pill: Panel
var time_pill_sb: StyleBoxFlat
var time_lbl: Label
var check_panel: Panel
var phone_alert: Panel
var snooze_lbl: Label
var meet_lbl: Label

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.68, 0.78, 0.90), Color(0.76, 0.84, 0.96), 0.45, 0.98)
	build_light_rig(
		Color(0.92, 0.96, 1.0), 1.65, Vector3(-38, -32, 0),
		Color(0.68, 0.84, 1.0), 1.0, Vector3(-18, 150, 0),
		Color(0.85, 0.88, 0.94), 0.35
	)
	build_room()
	build_series_tag("DDD // MILO", Color(0.10, 0.12, 0.18, 0.60))
	build_hud()
	make_camera()
	update_scene(0.0)

func build_room() -> void:
	# Walls & hardwood floor
	box(Vector3(10, 6.5, 0.12), Color(0.28, 0.24, 0.22), Vector3(0, 3.0, -1.65))
	box(Vector3(10, 0.12, 8), Color(0.32, 0.23, 0.17), Vector3(0, -0.06, 0))
	box(Vector3(10, 0.14, 0.04), Color(0.36, 0.32, 0.28), Vector3(0, 0.07, -1.58))

	# Tall window on back-left
	box(Vector3(1.18, 1.85, 0.06), Color(0.15, 0.13, 0.12), Vector3(-0.88, 2.10, -1.58))
	window_glass = box(Vector3(1.04, 1.70, 0.02), Color(0.88, 0.95, 1.0), Vector3(-0.88, 2.10, -1.54), null, glow_mat(Color(0.88, 0.95, 1.0), 1.6))
	box(Vector3(0.04, 1.70, 0.03), Color(0.15, 0.13, 0.12), Vector3(-0.88, 2.10, -1.51))
	box(Vector3(1.04, 0.04, 0.03), Color(0.15, 0.13, 0.12), Vector3(-0.88, 2.10, -1.51))

	# Wooden nightstand on right with alarm clock
	box(Vector3(0.84, 0.72, 0.58), Color(0.34, 0.23, 0.15), Vector3(0.82, 0.36, -0.58))
	var clk := Node3D.new(); clk.position = Vector3(0.76, 0.72, -0.46); clk.rotation_degrees.y = -16.0; add_child(clk)
	box(Vector3(0.58, 0.32, 0.20), Color(0.13, 0.13, 0.16), Vector3(0, 0.16, 0), clk, gloss(Color(0.13, 0.13, 0.16), 0.26))
	box(Vector3(0.50, 0.24, 0.02), Color(0.04, 0.04, 0.06), Vector3(0, 0.16, 0.105), clk, unshaded(Color(0.04, 0.04, 0.06)))
	clock_lbl = label3d("8:42", 98, Color(1.0, 0.28, 0.26), Vector3(0, 0.16, 0.12), clk, font_black)

	# Warm table lamp behind clock
	cyl(0.09, 0.05, Color(0.82, 0.70, 0.45), Vector3(1.00, 0.74, -0.72))
	cyl(0.022, 0.34, Color(0.82, 0.70, 0.45), Vector3(1.00, 0.91, -0.72))
	var lsh := CylinderMesh.new(); lsh.top_radius = 0.12; lsh.bottom_radius = 0.22; lsh.height = 0.26
	mi(lsh, glow_mat(Color(1.0, 0.84, 0.52), 0.9), Vector3(1.00, 1.14, -0.72))
	sun_lamp = omni(Color(1.0, 0.80, 0.44), 0.0, 5.2, Vector3(0.80, 1.35, -0.30), false)

	# ---- Props on left-front: Neon running shoes + Green water bottle + Salad bowl ----
	shoes_group = Node3D.new()
	shoes_group.position = Vector3(-0.72, 0.0, 0.12)
	add_child(shoes_group)
	var m_neon := gloss(Color(0.58, 0.96, 0.24), 0.32)
	var m_sole := clay(Color(0.96, 0.96, 0.98), 0.5)
	for i in 2:
		var sx := -0.14 + i * 0.26
		var sh := Node3D.new(); sh.position = Vector3(sx, 0, 0); sh.rotation_degrees.y = 14.0; shoes_group.add_child(sh)
		box(Vector3(0.18, 0.06, 0.38), Color(0.96, 0.96, 0.98), Vector3(0, 0.03, 0), sh, m_sole)
		sph(0.105, Color(0.58, 0.96, 0.24), Vector3(0, 0.095, 0.04), sh, Vector3(0.85, 0.65, 1.55), m_neon)
		cyl(0.072, 0.10, Color(0.58, 0.96, 0.24), Vector3(0, 0.11, -0.09), sh, m_neon)
	cyl(0.075, 0.36, Color(0.20, 0.78, 0.46), Vector3(-0.36, 0.18, -0.18), shoes_group, gloss(Color(0.20, 0.78, 0.46), 0.22))
	cyl(0.045, 0.06, Color(0.14, 0.14, 0.16), Vector3(-0.36, 0.38, -0.18), shoes_group)
	var bowl := CylinderMesh.new(); bowl.top_radius = 0.18; bowl.bottom_radius = 0.11; bowl.height = 0.12
	mi(bowl, gloss(Color(0.92, 0.90, 0.85), 0.28), Vector3(0.32, 0.06, -0.22), shoes_group)
	for k in [Vector3(0.27, 0.12, -0.22), Vector3(0.35, 0.13, -0.24), Vector3(0.33, 0.12, -0.17)]:
		sph(0.065, Color(0.28, 0.74, 0.24), k, shoes_group, Vector3(1.1, 0.65, 1.0))

	# 3D Cobweb draped over shoes (visible on Monday!)
	cobweb_group = Node3D.new()
	cobweb_group.position = Vector3(-0.72, 0.18, 0.16)
	add_child(cobweb_group)
	var m_web := unshaded(Color(0.92, 0.95, 1.0, 0.80))
	for a in [-38.0, -14.0, 12.0, 36.0, 72.0, 108.0]:
		var strand := box(Vector3(0.62, 0.009, 0.009), Color.WHITE, Vector3(0, 0.04, 0.05), cobweb_group, m_web)
		strand.rotation_degrees.z = a
	var ring1 := torus(0.12, 0.129, Color.WHITE, Vector3(0, 0.04, 0.05), cobweb_group)
	ring1.material_override = m_web; ring1.rotation_degrees.x = 90.0
	var ring2 := torus(0.22, 0.229, Color.WHITE, Vector3(0, 0.04, 0.05), cobweb_group)
	ring2.material_override = m_web; ring2.rotation_degrees.x = 90.0

	# ---- Flashback: Standing proud Sunday Milo ----
	milo_sun = MiloRig.new()
	milo_sun.position = Vector3(-0.04, 0.0, -0.35)
	add_child(milo_sun)
	milo_sun.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), true, true, 1.05)
	milo_sun.visible = false

	# ---- Monday: Sideways face-down defeated Milo so silhouette + hoodie + giant iced coffee read 100% cleanly! ----
	milo_mon = MiloRig.new()
	milo_mon.position = Vector3(-0.68, 0.24, 0.62)
	milo_mon.rotation_degrees = Vector3(88, 92, 0)
	add_child(milo_mon)
	milo_mon.build(Color(0.26, 0.42, 0.48), Color(0.84, 0.42, 0.24), true, false, 0.96)
	milo_mon.set_expression("defeated")
	milo_mon.set_arms(Vector3(-165, 0, 12), Vector3(-168, 0, -10))

	# GIANT Iced Coffee prominently in right-foreground next to Milo's outstretched hand!
	iced_coffee = Node3D.new()
	iced_coffee.position = Vector3(0.56, 0.0, 0.76)

	# Twist props at 6.75s: Pink Donut Box + 2nd Iced Coffee + "FOR SALE: NEVER WORN" tag on shoes!
	donut_box = Node3D.new()
	donut_box.position = Vector3(0.32, 0.0, 0.24)
	add_child(donut_box)
	box(Vector3(0.58, 0.14, 0.44), Color(0.98, 0.56, 0.72), Vector3(0, 0.07, 0), donut_box, gloss(Color(0.98, 0.56, 0.72), 0.35))
	box(Vector3(0.60, 0.03, 0.46), Color(1.0, 0.68, 0.80), Vector3(0, 0.145, 0), donut_box, gloss(Color(1.0, 0.68, 0.80), 0.35))
	label3d("DONUTS", 46, Color(0.28, 0.08, 0.16), Vector3(0, 0.075, 0.228), donut_box, font_black)
	# 2nd giant iced coffee right on top/beside donut box
	var c2 := CylinderMesh.new(); c2.top_radius = 0.14; c2.bottom_radius = 0.095; c2.height = 0.40
	mi(c2, gloss(Color(0.62, 0.40, 0.24), 0.20), Vector3(0.42, 0.20, 0.10), donut_box)
	sph(0.14, Color(0.97, 0.98, 1.0), Vector3(0.42, 0.40, 0.10), donut_box, Vector3(1.0, 0.42, 1.0), gloss(Color(0.97, 0.98, 1.0), 0.18))
	cyl(0.016, 0.24, Color(0.10, 0.70, 0.36), Vector3(0.44, 0.52, 0.10), donut_box, gloss(Color(0.10, 0.70, 0.36), 0.2))
	donut_box.visible = false

	# Cardboard "FOR SALE: NEVER WORN" sign sticking out of cobwebbed shoes
	sale_tag = Node3D.new()
	sale_tag.position = Vector3(-0.42, 0.62, 0.18)
	add_child(sale_tag)
	box(Vector3(0.84, 0.34, 0.03), Color(0.96, 0.90, 0.72), Vector3.ZERO, sale_tag, clay(Color(0.96, 0.90, 0.72), 0.7))
	label3d("FOR SALE\nNEVER WORN", 44, Color(0.78, 0.12, 0.12), Vector3(0, 0.0, 0.022), sale_tag, font_black)
	sale_tag.visible = false
	add_child(iced_coffee)
	var cup := CylinderMesh.new(); cup.top_radius = 0.16; cup.bottom_radius = 0.11; cup.height = 0.46
	mi(cup, gloss(Color(0.66, 0.44, 0.28), 0.20), Vector3(0, 0.23, 0), iced_coffee)
	cyl(0.155, 0.09, Color(0.94, 0.88, 0.80), Vector3(0, 0.39, 0), iced_coffee, gloss(Color(0.94, 0.88, 0.80), 0.25))
	sph(0.16, Color(0.97, 0.98, 1.0), Vector3(0, 0.46, 0), iced_coffee, Vector3(1.0, 0.42, 1.0), gloss(Color(0.97, 0.98, 1.0), 0.18))
	var straw := cyl(0.018, 0.28, Color(0.10, 0.70, 0.36), Vector3(0.02, 0.60, 0), iced_coffee, gloss(Color(0.10, 0.70, 0.36), 0.2))
	straw.rotation_degrees.z = -12.0
	contact_shadow(0.22, Vector3(0, 0.002, 0), iced_coffee, 0.38)

func build_hud() -> void:
	time_pill = Panel.new()
	time_pill_sb = StyleBoxFlat.new()
	time_pill_sb.bg_color = Color(0.08, 0.11, 0.18, 0.94)
	time_pill_sb.border_color = Color(0.55, 0.82, 1.0, 0.95)
	time_pill_sb.set_border_width_all(5)
	time_pill_sb.set_corner_radius_all(28)
	time_pill.add_theme_stylebox_override("panel", time_pill_sb)
	time_pill.size = Vector2(860, 108)
	time_pill.position = Vector2(110, 145)
	time_pill.pivot_offset = Vector2(430, 54)
	ui.add_child(time_pill)

	time_lbl = mk_label("MONDAY  8:42 AM", 48, Color(0.84, 0.94, 1.0), Vector2(0, 0), font_black)
	time_lbl.size = Vector2(860, 108)
	time_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	time_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	time_pill.add_child(time_lbl)

	# Sunday flashback checklist badge
	check_panel = Panel.new()
	var sb_c := StyleBoxFlat.new()
	sb_c.bg_color = Color(0.08, 0.09, 0.08, 0.88)
	sb_c.border_color = Color(0.45, 0.96, 0.56, 0.88)
	sb_c.set_border_width_all(3)
	sb_c.set_corner_radius_all(18)
	check_panel.add_theme_stylebox_override("panel", sb_c)
	check_panel.size = Vector2(860, 82)
	check_panel.position = Vector2(110, 276)
	ui.add_child(check_panel)
	var cl := mk_label("✓ GYM 6 AM    ✓ SALAD    ✓ NO EXCUSES", 34, Color(0.76, 1.0, 0.80), Vector2(0, 0), font_black)
	cl.size = Vector2(860, 82); cl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; cl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	check_panel.add_child(cl)
	check_panel.visible = false

	# Monday phone alert card
	phone_alert = Panel.new()
	phone_alert_sb = StyleBoxFlat.new()
	var sb_p := phone_alert_sb
	sb_p.bg_color = Color(0.14, 0.05, 0.07, 0.94)
	sb_p.border_color = Color(1.0, 0.28, 0.30, 0.95)
	sb_p.set_border_width_all(5)
	sb_p.set_corner_radius_all(24)
	phone_alert.add_theme_stylebox_override("panel", sb_p)
	phone_alert.size = Vector2(780, 174)
	phone_alert.position = Vector2(150, 280)
	phone_alert.pivot_offset = Vector2(390, 87)
	ui.add_child(phone_alert)

	snooze_lbl = mk_label("SNOOZED  x9", 56, Color(1.0, 0.38, 0.36), Vector2(0, 16), font_black)
	snooze_lbl.size = Vector2(780, 72); snooze_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	phone_alert.add_child(snooze_lbl)
	meet_lbl = mk_label("MEETING IN 3 MIN", 35, Color(0.96, 0.94, 0.96), Vector2(0, 98), font_bold)
	meet_lbl.size = Vector2(780, 52); meet_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	phone_alert.add_child(meet_lbl)

func set_monday_look(t: float, second_visit: bool) -> void:
	var key: DirectionalLight3D = lights["key"]
	var rim: DirectionalLight3D = lights["rim"]
	milo_sun.visible = false
	milo_mon.visible = true
	cobweb_group.visible = true
	iced_coffee.visible = true
	check_panel.visible = false
	phone_alert.visible = true
	shoes_group.rotation_degrees = Vector3(0, -10, 4)

	env.background_color = Color(0.68, 0.78, 0.90)
	env.ambient_light_color = Color(0.76, 0.84, 0.96)
	key.light_color = Color(0.92, 0.96, 1.0); key.light_energy = 1.65
	rim.light_color = Color(0.68, 0.84, 1.0); rim.light_energy = 1.0
	sun_lamp.light_energy = 0.0
	var wm := window_glass.material_override as StandardMaterial3D
	wm.albedo_color = Color(0.88, 0.95, 1.0); wm.emission = Color(0.88, 0.95, 1.0); wm.emission_energy_multiplier = 1.7

	time_pill_sb.bg_color = Color(0.08, 0.11, 0.18, 0.94)
	time_pill_sb.border_color = Color(0.55, 0.82, 1.0, 0.95)
	time_lbl.text = "MONDAY  8:42 AM"
	time_lbl.add_theme_color_override("font_color", Color(0.82, 0.94, 1.0))
	clock_lbl.text = "8:42"
	clock_lbl.modulate = Color(1.0, 0.28, 0.26)

	milo_mon.breathe(t, 0.008, 1.1)
	if not second_visit:
		time_pill.scale = Vector2.ONE
		phone_alert_sb.bg_color = Color(0.14, 0.05, 0.07, 0.94)
		phone_alert_sb.border_color = Color(1.0, 0.28, 0.30, 0.95)
		snooze_lbl.add_theme_color_override("font_color", Color(1.0, 0.38, 0.36))
		snooze_lbl.text = "SNOOZED  x9"
		meet_lbl.text = "MEETING IN 3 MIN"
		phone_alert.scale = Vector2.ONE * (1.0 + 0.04 * sin(t * 16.0))
		iced_coffee.position.x = 0.56
		iced_coffee.rotation_degrees.z = 0.0
		donut_box.visible = false
		sale_tag.visible = false
	else:
		time_pill.scale = Vector2.ONE * (1.0 + 0.08 * spring(t, 4.55, 16.0, 9.0))
		if t >= 6.75:
			# TWIST + SILENT ESCALATION: Order delivered to floor + running shoes listed FOR SALE!
			phone_alert_sb.bg_color = Color(0.05, 0.14, 0.09, 0.95)
			phone_alert_sb.border_color = Color(0.32, 0.95, 0.58, 0.96)
			snooze_lbl.add_theme_color_override("font_color", Color(0.45, 1.0, 0.68))
			snooze_lbl.text = "DELIVERED TO FLOOR"
			meet_lbl.text = "6 DONUTS  +  ICED COFFEE #2"
			phone_alert.scale = Vector2.ONE * (1.0 + 0.09 * spring(t, 6.75, 16.0, 8.0))
			var dp := back_out(seg(t, 6.75, 7.10), 1.8)
			donut_box.visible = true
			donut_box.scale = Vector3.ONE * maxf(0.01, dp)
			var sp := back_out(seg(t, 7.15, 7.45), 1.9)
			sale_tag.visible = t >= 7.15
			sale_tag.scale = Vector3.ONE * maxf(0.01, sp)
		else:
			phone_alert_sb.bg_color = Color(0.14, 0.05, 0.07, 0.94)
			phone_alert_sb.border_color = Color(1.0, 0.28, 0.30, 0.95)
			snooze_lbl.add_theme_color_override("font_color", Color(1.0, 0.38, 0.36))
			snooze_lbl.text = "SNOOZED  x10"
			meet_lbl.text = "MEETING STARTED 2 MIN AGO"
			phone_alert.scale = Vector2.ONE * (1.0 + 0.07 * spring(t, 4.55, 16.0, 9.0))
			donut_box.visible = false
			sale_tag.visible = false
		var drag := ease_io(seg(t, 7.20, 8.90))
		iced_coffee.position.x = lerpf(0.56, 0.42, drag)
		iced_coffee.rotation_degrees.z = 3.0 * sin(t * 2.8) * drag

func update_scene(t: float) -> void:
	update_series_tag(t)
	var key: DirectionalLight3D = lights["key"]
	var rim: DirectionalLight3D = lights["rim"]

	if t < 1.85:
		# ---- BEAT 1 (0.0-1.85s): OPEN DIRECTLY IN MONDAY 8:42 AM PAIN ----
		set_monday_look(t, false)
	elif t < 4.55:
		# ---- BEAT 2 (1.85-4.55s): WARM GOLDEN FLASHBACK — 10 HOURS EARLIER ----
		milo_sun.visible = true
		milo_mon.visible = false
		cobweb_group.visible = false
		iced_coffee.visible = false
		donut_box.visible = false
		sale_tag.visible = false
		check_panel.visible = true
		phone_alert.visible = false
		shoes_group.rotation_degrees = Vector3.ZERO

		env.background_color = Color(0.11, 0.08, 0.07)
		env.ambient_light_color = Color(0.58, 0.46, 0.36)
		key.light_color = Color(1.0, 0.84, 0.56); key.light_energy = 1.35
		rim.light_color = Color(1.0, 0.72, 0.45); rim.light_energy = 0.85
		sun_lamp.light_energy = 2.0
		var wm := window_glass.material_override as StandardMaterial3D
		wm.albedo_color = Color(0.16, 0.14, 0.30); wm.emission = Color(0.16, 0.14, 0.30); wm.emission_energy_multiplier = 0.75

		time_pill_sb.bg_color = Color(0.12, 0.09, 0.06, 0.92)
		time_pill_sb.border_color = Color(1.0, 0.78, 0.32, 0.95)
		time_lbl.text = "10 HRS EARLIER  •  SUN 10 PM"
		time_lbl.add_theme_color_override("font_color", Color(1.0, 0.90, 0.62))
		time_pill.scale = Vector2.ONE * (1.0 + 0.07 * spring(t, 1.85, 16.0, 9.0))
		clock_lbl.text = "6:00"
		clock_lbl.modulate = Color(0.36, 0.98, 0.62)

		milo_sun.breathe(t, 0.018, 2.2)
		milo_sun.set_expression("smug")
		milo_sun.set_head_rot(Vector3(sin(t * 4.5) * 8.0, 6.0 * sin(t * 1.6), 0))
		var pump := sin(t * 5.2) * 14.0
		milo_sun.set_arms(Vector3(-35 + pump, 10, 14), Vector3(-55 - pump, -12, -16), Vector3(-45, 0, 0), Vector3(-55, 0, 0))
	else:
		# ---- BEAT 3 (4.55-9.8s): SMASH CUT BACK TO MONDAY + SILENT ESCALATION ----
		set_monday_look(t, true)

	var shots := [
		{"t": 0.0,  "pos": Vector3(0.06, 1.44, 5.30), "target": Vector3(0.06, 0.72, 0.15), "fov": 44.0},
		{"t": 1.84, "pos": Vector3(0.06, 1.42, 5.15), "target": Vector3(0.06, 0.72, 0.15), "fov": 44.0},
		{"t": 1.85, "pos": Vector3(0.04, 1.48, 5.45), "target": Vector3(0.02, 1.02, -0.15), "fov": 44.0, "cut": true},
		{"t": 4.54, "pos": Vector3(0.08, 1.44, 5.10), "target": Vector3(0.06, 1.00, -0.20), "fov": 43.0},
		{"t": 4.55, "pos": Vector3(0.06, 1.44, 5.30), "target": Vector3(0.06, 0.72, 0.15), "fov": 44.0, "cut": true},
		{"t": 9.80, "pos": Vector3(-0.02, 1.28, 4.95), "target": Vector3(-0.02, 0.62, 0.25), "fov": 43.0},
	]
	var sh := Vector3.ZERO
	if (t >= 0.0 and t < 0.35) or (t >= 4.55 and t < 4.78):
		sh = Vector3(sin(t * 95.0) * 0.035, cos(t * 88.0) * 0.025, 0)
	shot_cam(t, shots, sh)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
