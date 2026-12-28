extends "res://kit/kit.gd"
# godot_12_volt_charger: Stealth Motivation #1 (Paradoxical Reactance + Psychological Distance)
# Character: Volt (kit/volt.gd) — original 3D glowing smartphone-battery creature.
# 10.0s (300 frames @ 30fps).
# Beat 1 (0.0-3.0s): Frame-1 hook "Do not get up. EFFORT IS A TRAP." Volt lies flat on carpet at 2%
#                    flashing red, groaning & scrolling tiny phone, 2 feet from a sparkling wall charger.
# Beat 2 (3.0-6.5s): Volt stretches one stubby arm halfway toward charger, decides it's "TOO FAR",
#                    drops arm with thud -> hits 1%, keeps scrolling.
# Beat 3 (6.5-10.0s): Power-down to 0%! Visor dies (X_X), phone drops dark. Dead silence (7.4-10.0s):
#                     camera pulls slightly wide -> glowing "0.6 METERS AWAY" bracket pops on between
#                     Volt's foot and the sparkling charger + "0% • STILL DIDN'T MOVE".

const VoltRig := preload("res://kit/volt.gd")
const TOTAL := 10.0
const FPS := 30.0

var frame := 0
var volt: Node3D
var charger_plug: Node3D
var charger_glow: OmniLight3D
var sparkles: Array = []
var dropped_phone: Node3D
var dist_bracket: Node3D
var dist_lbl: Label3D
var too_far_bubble: Node3D

# 2D HUD
var hook_card: Panel
var status_pill: Panel
var status_lbl: Label
var status_sb: StyleBoxFlat
var end_card: Panel

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.10, 0.10, 0.16), Color(0.22, 0.20, 0.30), 0.44, 0.90)
	build_light_rig(
		Color(1.0, 0.88, 0.72), 1.05, Vector3(-44, -28, 0),
		Color(0.45, 0.82, 1.0), 0.65, Vector3(-20, 148, 0),
		Color(0.86, 0.62, 0.50), 0.28
	)
	build_room()
	build_hud()
	make_camera()
	update_scene(0.0)

func build_room() -> void:
	# Cozy late-night living room floor & plush woven terracotta-cream rug
	box(Vector3(12.0, 0.14, 10.0), Color(0.22, 0.16, 0.14), Vector3(0, -0.07, 0), self, clay(Color(0.22, 0.16, 0.14), 0.78))
	# Plush carpet pad
	box(Vector3(4.6, 0.05, 3.2), Color(0.46, 0.33, 0.27), Vector3(-0.1, 0.025, 0.1), self, fabric(Color(0.46, 0.33, 0.27)))
	# Subtle cream rug border stripes
	box(Vector3(4.2, 0.054, 0.10), Color(0.68, 0.58, 0.50), Vector3(-0.1, 0.026, -1.25), self, fabric(Color(0.68, 0.58, 0.50)))
	box(Vector3(4.2, 0.054, 0.10), Color(0.68, 0.58, 0.50), Vector3(-0.1, 0.026, 1.45), self, fabric(Color(0.68, 0.58, 0.50)))

	# Back bedroom/living wall + baseboard
	box(Vector3(12.0, 5.5, 0.16), Color(0.18, 0.19, 0.28), Vector3(0, 2.7, -1.85), self, clay(Color(0.18, 0.19, 0.28), 0.88))
	box(Vector3(12.0, 0.16, 0.08), Color(0.88, 0.86, 0.82), Vector3(0, 0.08, -1.75), self, clay(Color(0.88, 0.86, 0.82), 0.65))

	# Cozy couch edge on far left for scale & context
	box(Vector3(1.6, 0.95, 1.8), Color(0.26, 0.34, 0.44), Vector3(-2.5, 0.48, -0.7), self, fabric(Color(0.26, 0.34, 0.44)))

	# Wall power outlet on back-right wall
	box(Vector3(0.32, 0.46, 0.05), Color(0.95, 0.95, 0.96), Vector3(1.48, 0.62, -1.74), self, gloss(Color(0.95, 0.95, 0.96), 0.24))
	box(Vector3(0.16, 0.20, 0.12), Color(0.98, 0.98, 1.0), Vector3(1.48, 0.62, -1.66), self, gloss(Color(0.98, 0.98, 1.0), 0.20))
	# Glowing mint-green charging indicator LED on wall brick
	box(Vector3(0.06, 0.06, 0.02), Color(0.20, 1.0, 0.62), Vector3(1.48, 0.66, -1.59), self, glow_mat(Color(0.20, 1.0, 0.62), 1.8))

	# Glowing white-and-mint charging cord curving cleanly from outlet down to carpet near Volt!
	var m_cord := glow_mat(Color(0.76, 1.0, 0.90), 0.65)
	var pts := [
		Vector3(1.48, 0.52, -1.60), Vector3(1.46, 0.26, -1.42), Vector3(1.36, 0.08, -1.05),
		Vector3(1.24, 0.07, -0.60), Vector3(1.14, 0.07, -0.15), Vector3(1.06, 0.07, 0.20),
	]
	for i in pts.size() - 1:
		var a: Vector3 = pts[i]
		var b: Vector3 = pts[i + 1]
		var mid := (a + b) * 0.5
		var seg_n := cyl(0.026, a.distance_to(b) + 0.02, Color(0.76, 1.0, 0.90), mid, self, m_cord)
		seg_n.look_at_from_position(mid, b, Vector3.UP)
		seg_n.rotate_object_local(Vector3.RIGHT, PI * 0.5)

	# Bright sparkling charger plug tip resting on the carpet right next to Volt!
	charger_plug = Node3D.new()
	charger_plug.position = Vector3(1.00, 0.08, 0.30)
	charger_plug.rotation_degrees = Vector3(0, -18, 0)
	add_child(charger_plug)
	box(Vector3(0.14, 0.09, 0.24), Color(0.96, 0.98, 1.0), Vector3(0, 0, 0), charger_plug, gloss(Color(0.96, 0.98, 1.0), 0.18))
	# Glowing mint USB-C tip pointing toward Volt
	box(Vector3(0.09, 0.05, 0.10), Color(0.24, 1.0, 0.68), Vector3(-0.08, 0, 0.12), charger_plug, glow_mat(Color(0.24, 1.0, 0.68), 1.9))
	# Glowing halo ring around charger tip on carpet so viewer spots it in 0.2s!
	var ring := torus(0.18, 0.22, Color(0.24, 1.0, 0.68), Vector3(0, -0.02, 0.04), charger_plug)
	ring.material_override = glow_mat(Color(0.24, 1.0, 0.68), 1.35)
	charger_glow = omni(Color(0.24, 1.0, 0.68), 1.8, 3.0, Vector3(1.00, 0.35, 0.30), false)

	# Floating sparkle motes rising around the charger plug
	var m_sp := glow_mat(Color(0.45, 1.0, 0.78), 1.9)
	for i in 6:
		var sp := sph(0.032, Color(0.45, 1.0, 0.78), Vector3(1.0, 0.2, 0.3), self, Vector3.ONE, m_sp)
		sparkles.append(sp)

	# Volt lying flat/reclined on his back on the plush carpet (left-center, feet pointing toward charger!)
	volt = VoltRig.new()
	volt.build(1.05)
	volt.position = Vector3(-0.62, 0.36, 0.26)
	# Reclined flat on carpet facing slightly upward & toward camera so visor + liquid bar read crystal clear!
	volt.rotation_degrees = Vector3(-52.0, 14.0, -78.0)
	add_child(volt)
	contact_shadow(0.62, Vector3(-0.50, 0.055, 0.26), self, 0.40, Vector3(1.5, 1.0, 0.9))

	# Dropped dark phone on carpet (hidden until 0% blackout at 6.65s)
	dropped_phone = Node3D.new()
	dropped_phone.position = Vector3(-0.58, 0.07, 0.72)
	dropped_phone.rotation_degrees = Vector3(-90, 22, 0)
	dropped_phone.visible = false
	add_child(dropped_phone)
	box(Vector3(0.20, 0.34, 0.025), Color(0.08, 0.09, 0.12), Vector3.ZERO, dropped_phone, gloss(Color(0.08, 0.09, 0.12), 0.22))
	box(Vector3(0.175, 0.30, 0.012), Color(0.02, 0.02, 0.03), Vector3(0, 0, 0.012), dropped_phone, unshaded(Color(0.02, 0.02, 0.03)))

	# 3D "TOO FAR..." thought bubble above Volt during reach beat (4.3-5.6s)
	too_far_bubble = Node3D.new()
	too_far_bubble.position = Vector3(-0.08, 1.08, 0.30)
	too_far_bubble.visible = false
	add_child(too_far_bubble)
	box(Vector3(0.76, 0.28, 0.06), Color(0.09, 0.10, 0.15), Vector3.ZERO, too_far_bubble, unshaded(Color(0.09, 0.10, 0.15)))
	label3d("TOO FAR.", 58, Color(1.0, 0.42, 0.38), Vector3(0, 0, 0.04), too_far_bubble, font_black)

	# Silent 3D glowing measurement bracket between Volt's foot and the charger ("0.6 METERS AWAY")
	dist_bracket = Node3D.new()
	dist_bracket.position = Vector3(0.30, 0.52, 0.50)
	dist_bracket.visible = false
	add_child(dist_bracket)
	var m_meas := glow_mat(Color(0.32, 1.0, 0.72), 1.65)
	# Horizontal line + two vertical end ticks
	box(Vector3(0.92, 0.032, 0.032), Color(0.32, 1.0, 0.72), Vector3(0, 0, 0), dist_bracket, m_meas)
	box(Vector3(0.032, 0.20, 0.032), Color(0.32, 1.0, 0.72), Vector3(-0.46, 0, 0), dist_bracket, m_meas)
	box(Vector3(0.032, 0.20, 0.032), Color(0.32, 1.0, 0.72), Vector3(0.46, 0, 0), dist_bracket, m_meas)
	# Dark backing pill behind distance text for razor-sharp readability
	box(Vector3(1.24, 0.28, 0.04), Color(0.06, 0.08, 0.12), Vector3(0, 0.24, 0), dist_bracket, unshaded(Color(0.06, 0.08, 0.12)))
	dist_lbl = label3d("0.6 METERS AWAY", 52, Color(0.36, 1.0, 0.74), Vector3(0, 0.24, 0.035), dist_bracket, font_black)

func build_hud() -> void:
	build_series_tag("DDD // VOLT", Color(0.86, 0.90, 0.96, 0.55))

	# Frame-1 Hook Card (Stealth Motivation via Paradoxical Reactance)
	hook_card = Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.08, 0.09, 0.14, 0.95)
	hsb.border_color = Color(1.0, 0.34, 0.30, 0.95)
	hsb.set_border_width_all(5)
	hsb.set_corner_radius_all(26)
	hook_card.add_theme_stylebox_override("panel", hsb)
	hook_card.size = Vector2(888, 152)
	hook_card.position = Vector2(56, 118)
	ui.add_child(hook_card)
	var h1 := mk_label("Do not get up.", 46, Color(0.98, 0.97, 0.95), Vector2(0, 14), font_black)
	h1.size = Vector2(888, 56)
	h1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h1)
	var h2 := mk_label("EFFORT IS A TRAP.", 50, Color(1.0, 0.42, 0.32), Vector2(0, 74), font_black)
	h2.size = Vector2(888, 62)
	h2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h2)

	# Live Battery Status Pill
	status_pill = Panel.new()
	status_sb = StyleBoxFlat.new()
	status_sb.bg_color = Color(0.10, 0.08, 0.13, 0.93)
	status_sb.border_color = Color(1.0, 0.26, 0.26, 0.95)
	status_sb.set_border_width_all(4)
	status_sb.set_corner_radius_all(20)
	status_pill.add_theme_stylebox_override("panel", status_sb)
	status_pill.size = Vector2(820, 72)
	status_pill.position = Vector2(90, 292)
	status_pill.pivot_offset = Vector2(410, 36)
	ui.add_child(status_pill)
	status_lbl = mk_label("BATTERY: 2%  •  CHARGER: 0.6 M AWAY", 30, Color(1.0, 0.88, 0.86), Vector2(0, 15), font_black)
	status_lbl.size = Vector2(820, 46)
	status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_pill.add_child(status_lbl)

	# Silent Visual Escalation Card at Bottom (safe zone y = 1255..1405)
	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.07, 0.08, 0.13, 0.96)
	dsb.border_color = Color(0.32, 1.0, 0.72, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(26)
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(860, 144)
	end_card.position = Vector2(70, 1255)
	end_card.pivot_offset = Vector2(430, 72)
	end_card.visible = false
	ui.add_child(end_card)
	var el := mk_label("0%  •  STILL DIDN'T MOVE.", 44, Color(0.36, 1.0, 0.74), Vector2(0, 44), font_black)
	el.size = Vector2(860, 64)
	el.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(el)

func update_scene(t: float) -> void:
	update_series_tag(t)

	# Animate sparkling charger motes continuously (tempting, effortlessly close!)
	charger_glow.light_energy = 1.65 + sin(t * 6.5) * 0.45
	for i in sparkles.size():
		var sp: MeshInstance3D = sparkles[i]
		var cyc := fmod(t * 0.75 + float(i) * 0.167, 1.0)
		var ang := float(i) * 1.05 + t * 1.4
		sp.position = Vector3(1.00 + cos(ang) * 0.22, 0.10 + cyc * 0.58, 0.30 + sin(ang) * 0.22)
		var s := sin(cyc * PI) * 1.1
		sp.scale = Vector3.ONE * maxf(0.01, s)

	var flash := 0.85 + 0.75 * absf(sin(t * 7.5))

	if t < 3.0:
		# Beat 1: Lying at 2%, flashing red, groaning & scrolling tiny phone
		volt.set_battery(0.10, flash)
		volt.set_face("groan" if sin(t * 2.2) > 0.2 else "scroll")
		volt.phone_prop.visible = true
		dropped_phone.visible = false
		too_far_bubble.visible = false
		dist_bracket.visible = false
		volt.body_pivot.position = Vector3(0, sin(t * 3.5) * 0.018, 0)
		# Left arm holds tiny glowing phone up over face, right arm lazily rests
		volt.arm_l.rotation_degrees = Vector3(-95.0 + sin(t * 5.0) * 4.0, 22.0, -24.0)
		volt.arm_r.rotation_degrees = Vector3(-18.0, 0.0, 28.0)
		volt.leg_l.rotation_degrees = Vector3(sin(t * 4.0) * 10.0, 0, -6.0)
		volt.leg_r.rotation_degrees = Vector3(-sin(t * 4.0) * 10.0, 0, 6.0)
		status_lbl.text = "BATTERY: 2%  •  CHARGER: 0.6 M AWAY"
	elif t < 6.6:
		# Beat 2: Half-hearted reach toward charger -> "TOO FAR" -> drops to 1%, resumes scrolling
		var reach_in := ease_io(seg(t, 3.0, 4.15))
		var reach_back := ease_in(seg(t, 4.85, 5.35))
		var reach := reach_in * (1.0 - reach_back)
		var dropped_1 := t >= 5.35
		volt.set_battery(0.05 if dropped_1 else 0.09, flash * (1.2 if dropped_1 else 1.0))
		volt.set_face("reach" if reach > 0.25 else "scroll")
		volt.phone_prop.visible = true
		dropped_phone.visible = false
		dist_bracket.visible = false
		# Reach right arm partway toward charger, twitching slightly
		volt.arm_r.rotation_degrees = Vector3(lerpf(-18.0, -18.0, reach), lerpf(0.0, -25.0, reach), lerpf(28.0, 128.0, reach) + sin(t * 18.0) * 2.5 * reach)
		volt.arm_l.rotation_degrees = Vector3(lerpf(-95.0, -72.0, reach) + sin(t * 5.0) * 3.0, 22.0, -24.0)
		volt.body_pivot.position = Vector3(reach * 0.08, 0.0, 0.0)
		# Head/body tiny shake "nope" at 4.35-4.85
		var shake_no := sin(t * 20.0) * 6.0 * seg(t, 4.25, 4.45) * (1.0 - seg(t, 4.75, 4.95))
		volt.body_pivot.rotation_degrees = Vector3(0, shake_no, 0)
		too_far_bubble.visible = t >= 4.20 and t < 5.35
		if too_far_bubble.visible:
			var bs := back_out(seg(t, 4.20, 4.45))
			too_far_bubble.scale = Vector3.ONE * bs
		if dropped_1:
			status_lbl.text = "BATTERY: 1%  •  DECIDED IT'S TOO FAR"
		else:
			status_lbl.text = "BATTERY: 2%  •  REACHING..."
	else:
		# Beat 3: 6.6s power-down to 0%! Visor X_X, phone drops dark, then silent 0.6m measurement escalation
		volt.set_battery(0.0, 0.0)
		volt.set_face("dead")
		volt.phone_prop.visible = false
		dropped_phone.visible = true
		too_far_bubble.visible = false
		var slump := ease_out(seg(t, 6.6, 6.95))
		volt.body_pivot.position = Vector3(0, -0.04 * slump, 0)
		volt.body_pivot.rotation_degrees = Vector3(0, 0, 0)
		volt.arm_l.rotation_degrees = Vector3(lerpf(-95.0, -12.0, slump), 10.0, -34.0)
		volt.arm_r.rotation_degrees = Vector3(-12.0, 0.0, 32.0)
		volt.leg_l.rotation_degrees = Vector3(0, 0, -12.0)
		volt.leg_r.rotation_degrees = Vector3(0, 0, 12.0)
		status_lbl.text = "BATTERY: 0%  •  POWERED OFF"
		status_sb.border_color = Color(0.55, 0.58, 0.66, 0.90)

		# Silent visual escalation at 7.4s: glowing "0.6 METERS AWAY" measurement bracket pops in silently!
		if t >= 7.40:
			dist_bracket.visible = true
			var bu := back_out(seg(t, 7.40, 7.72))
			dist_bracket.scale = Vector3(bu, bu, bu)
		if t >= 7.85:
			end_card.visible = true
			var eu := back_out(seg(t, 7.85, 8.20))
			end_card.scale = Vector2(eu, eu)
			end_card.modulate.a = clamp01(seg(t, 7.85, 8.05))

	# Keep hook card up for the first 3.2s, then lift status pill cleanly to top band
	if t < 3.15:
		hook_card.visible = true
		hook_card.modulate.a = 1.0 - ease_in(seg(t, 2.85, 3.15))
		status_pill.position.y = 292.0
	else:
		hook_card.visible = false
		status_pill.position.y = lerpf(292.0, 134.0, ease_io(seg(t, 3.15, 3.55)))

	# Shot-based camera: clear 3/4 wide-medium showing BOTH Volt AND the sparkling charger!
	var shots := [
		{"t": 0.0,  "pos": Vector3(0.22, 2.35, 4.75), "target": Vector3(0.16, 0.34, 0.10), "fov": 48.0},
		{"t": 3.0,  "pos": Vector3(0.20, 2.15, 4.35), "target": Vector3(0.18, 0.34, 0.12), "fov": 47.0},
		{"t": 6.5,  "pos": Vector3(0.18, 2.10, 4.30), "target": Vector3(0.18, 0.34, 0.15), "fov": 47.0},
		{"t": 7.4,  "pos": Vector3(0.22, 2.55, 4.95), "target": Vector3(0.18, 0.30, 0.16), "fov": 48.0},
		{"t": 10.0, "pos": Vector3(0.22, 2.62, 5.05), "target": Vector3(0.18, 0.30, 0.16), "fov": 48.0},
	]
	shot_cam(t, shots)
	if too_far_bubble.visible:
		face_camera(too_far_bubble, cam.global_position)
	if dist_bracket.visible:
		face_camera(dist_bracket, cam.global_position)

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit()
