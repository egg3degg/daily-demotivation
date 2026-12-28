extends "res://kit/kit.gd"
# godot_13_pip_garbage_draft: Stealth Motivation #2 (Shame-Killing Low Bar + Defensive Pessimism)
# Character: Pip (kit/pip.gd) — original 3D geometric/alien crystal thinker creature.
# 10.5s (315 frames @ 30fps).
# Beat 1 (0.0-5.0s): Hook "Make it perfect OR DON'T START." Pip stares at towering "MASTERPIECE_FINAL"
#                    monolith (0 WORDS), inflates 2.1x crimson vibrating violently, spawning red warning bubbles
#                    ("TOO CRINGE", "WHAT IF IT FLOPS", "NEEDS RESEARCH").
# Beat 2 (5.0-7.85s): Pip angrily slaps the title down -> swaps to "UGLY_DRAFT_v0"! Instantly snaps to
#                     sleek calm cyan, blur-types 0 -> 412 WORDS, stamps glowing green "DONE.pdf".
# Beat 3 (7.9-10.5s): Hard cut to silent split-stage comparison (dead silence 8.15-10.5s):
#                     Left: cobwebbed "MASTERPIECE_FINAL" (0 KB • DAY 47).
#                     Right: glowing green "UGLY_DRAFT_v0" (SENT • 12:04 PM) + chill cyan Pip waving.

const PipRig := preload("res://kit/pip.gd")
const TOTAL := 10.5
const FPS := 30.0
const CUT_T := 7.90

var frame := 0
var stage1: Node3D
var stage2: Node3D
var pip1: Node3D
var pip2: Node3D

# Stage 1 props
var monolith: Node3D
var mono_border_mat: StandardMaterial3D
var mono_title_lbl: Label3D
var mono_words_lbl: Label3D
var mono_body_lbl: Label3D
var done_badge: Node3D
var bubbles: Array = []
var keyboard_node: Node3D
var spider_node: Node3D
var spider_thread: MeshInstance3D
var client_pop: Node3D

# 2D HUD
var hook_card: Panel
var status_pill: Panel
var status_lbl: Label
var status_sb: StyleBoxFlat
var end_card: Panel

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.06, 0.07, 0.12), Color(0.18, 0.22, 0.34), 0.55, 1.04)
	build_light_rig(
		Color(0.95, 0.96, 1.0), 1.15, Vector3(-34, -26, 0),
		Color(0.32, 0.88, 1.0), 0.90, Vector3(-18, 152, 0),
		Color(0.60, 0.45, 0.85), 0.30
	)
	build_stage1()
	build_stage2()
	build_hud()
	make_camera()
	update_scene(0.0)

func build_stage1() -> void:
	stage1 = Node3D.new()
	add_child(stage1)

	# Sleek dark studio floor with subtle cyan grid strips
	box(Vector3(14.0, 0.12, 12.0), Color(0.08, 0.09, 0.15), Vector3(0, -0.06, 0), stage1, gloss(Color(0.08, 0.09, 0.15), 0.42))
	var m_grid := glow_mat(Color(0.16, 0.34, 0.48), 0.55)
	for gx in [-2.0, -1.0, 0.0, 1.0, 2.0]:
		box(Vector3(0.018, 0.008, 8.0), Color(0.16, 0.34, 0.48), Vector3(gx, 0.005, -0.5), stage1, m_grid)
	for gz in [-2.5, -1.5, -0.5, 0.5, 1.5]:
		box(Vector3(8.0, 0.008, 0.018), Color(0.16, 0.34, 0.48), Vector3(0, 0.005, gz), stage1, m_grid)

	# Towering floating monolith document behind/above Pip
	monolith = Node3D.new()
	monolith.position = Vector3(0.0, 1.62, -1.05)
	stage1.add_child(monolith)
	mono_border_mat = glow_mat(Color(1.0, 0.78, 0.24), 1.05)
	box(Vector3(2.26, 1.66, 0.08), Color(1.0, 0.78, 0.24), Vector3(0, 0, -0.02), monolith, mono_border_mat)
	box(Vector3(2.14, 1.54, 0.09), Color(0.09, 0.10, 0.16), Vector3(0, 0, 0.0), monolith, gloss(Color(0.09, 0.10, 0.16), 0.35))
	# Header bar
	box(Vector3(2.04, 0.34, 0.02), Color(0.15, 0.17, 0.25), Vector3(0, 0.54, 0.05), monolith, unshaded(Color(0.15, 0.17, 0.25)))
	mono_title_lbl = label3d("MASTERPIECE_FINAL", 84, Color(1.0, 0.84, 0.32), Vector3(0, 0.54, 0.075), monolith, font_black)
	mono_words_lbl = label3d("0 WORDS", 104, Color(1.0, 0.34, 0.36), Vector3(0, 0.04, 0.075), monolith, font_black)
	mono_body_lbl = label3d("|", 92, Color(0.75, 0.80, 0.90), Vector3(0, -0.36, 0.075), monolith, font_bold)

	# Glowing green DONE.pdf stamp badge (pops on at 7.35s)
	done_badge = Node3D.new()
	done_badge.position = Vector3(0.0, 0.02, 0.16)
	done_badge.rotation_degrees.z = -8.0
	done_badge.visible = false
	monolith.add_child(done_badge)
	box(Vector3(1.56, 0.48, 0.06), Color(0.14, 0.96, 0.56), Vector3.ZERO, done_badge, glow_mat(Color(0.14, 0.96, 0.56), 1.35))
	label3d("DONE.pdf", 108, Color(0.04, 0.14, 0.09), Vector3(0, 0, 0.045), done_badge, font_black)

	# Floating holographic mini keyboard in front of Pip (visible when typing)
	keyboard_node = Node3D.new()
	keyboard_node.position = Vector3(0.0, 0.56, 0.48)
	keyboard_node.rotation_degrees.x = -22.0
	keyboard_node.visible = false
	stage1.add_child(keyboard_node)
	box(Vector3(0.96, 0.04, 0.36), Color(0.18, 0.86, 1.0), Vector3.ZERO, keyboard_node, glow_mat(Color(0.18, 0.86, 1.0), 0.75))

	# Pip in foreground center-low
	pip1 = PipRig.new()
	pip1.build(0.86)
	pip1.position = Vector3(0.0, 0.82, 0.15)
	stage1.add_child(pip1)
	contact_shadow(0.55, Vector3(0.0, 0.01, 0.15), stage1, 0.42)

	# 3 crisp floating red overthinking warning bubbles around Pip
	var b_specs := [
		{"txt": "TOO CRINGE", "pos": Vector3(-0.52, 1.68, 0.45), "t0": 1.10},
		{"txt": "WHAT IF IT FLOPS?", "pos": Vector3(0.42, 1.98, 0.45), "t0": 2.25},
		{"txt": "NEEDS RESEARCH", "pos": Vector3(0.0, 2.34, 0.48), "t0": 3.40},
	]
	for bs in b_specs:
		var bn := Node3D.new()
		bn.position = bs["pos"]
		bn.visible = false
		stage1.add_child(bn)
		var w := 0.82 if bs["txt"].length() < 12 else (1.16 if bs["txt"].length() < 18 else 1.24)
		box(Vector3(w + 0.05, 0.28, 0.05), Color(1.0, 0.24, 0.28), Vector3(0, 0, -0.01), bn, glow_mat(Color(1.0, 0.24, 0.28), 1.35))
		box(Vector3(w, 0.23, 0.06), Color(0.14, 0.04, 0.06), Vector3.ZERO, bn, unshaded(Color(0.14, 0.04, 0.06)))
		label3d(bs["txt"], 46, Color(1.0, 0.90, 0.90), Vector3(0, 0, 0.04), bn, font_black)
		bubbles.append({"node": bn, "t0": bs["t0"], "base": bs["pos"]})

func build_stage2() -> void:
	# Silent split-stage comparison: cobwebbed MASTERPIECE_FINAL vs glowing green UGLY_DRAFT_v0
	stage2 = Node3D.new()
	stage2.visible = false
	add_child(stage2)

	box(Vector3(14.0, 0.12, 12.0), Color(0.07, 0.08, 0.13), Vector3(0, -0.06, 0), stage2, gloss(Color(0.07, 0.08, 0.13), 0.48))
	# Vertical split divider line
	box(Vector3(0.04, 3.8, 0.06), Color(0.28, 0.32, 0.44), Vector3(0, 1.8, -0.8), stage2, unshaded(Color(0.28, 0.32, 0.44)))

	# LEFT: Dusty cobwebbed MASTERPIECE_FINAL (0 KB • DAY 47)
	var left_doc := Node3D.new()
	left_doc.position = Vector3(-0.74, 1.50, -0.85)
	stage2.add_child(left_doc)
	box(Vector3(1.58, 1.76, 0.08), Color(0.28, 0.30, 0.36), Vector3(0, 0, -0.02), left_doc, clay(Color(0.28, 0.30, 0.36), 0.85))
	box(Vector3(1.48, 1.66, 0.09), Color(0.11, 0.12, 0.16), Vector3(0, 0, 0), left_doc, clay(Color(0.11, 0.12, 0.16), 0.90))
	label3d("MASTERPIECE
_FINAL", 64, Color(0.56, 0.58, 0.65), Vector3(0, 0.46, 0.06), left_doc, font_black)
	label3d("0 KB", 104, Color(0.68, 0.42, 0.42), Vector3(0, -0.06, 0.06), left_doc, font_black)
	label3d("DAY 47", 72, Color(0.52, 0.54, 0.62), Vector3(0, -0.48, 0.06), left_doc, font_bold)
	# Crisp geometric cobweb strands draped across top-left corner of MASTERPIECE_FINAL
	var m_web := unshaded(Color(0.76, 0.78, 0.84, 0.78))
	var web_segs := [
		[Vector3(-0.64, 0.82, 0.08), Vector3(-0.08, 0.82, 0.08)],
		[Vector3(-0.64, 0.82, 0.08), Vector3(-0.18, 0.48, 0.08)],
		[Vector3(-0.64, 0.82, 0.08), Vector3(-0.40, 0.26, 0.08)],
		[Vector3(-0.64, 0.82, 0.08), Vector3(-0.64, 0.18, 0.08)],
		[Vector3(-0.28, 0.82, 0.08), Vector3(-0.36, 0.62, 0.08)],
		[Vector3(-0.36, 0.62, 0.08), Vector3(-0.48, 0.46, 0.08)],
		[Vector3(-0.48, 0.46, 0.08), Vector3(-0.64, 0.38, 0.08)],
	]
	for ws in web_segs:
		var a: Vector3 = left_doc.position + ws[0]; var b: Vector3 = left_doc.position + ws[1]
		var mid := (a + b) * 0.5
		var ln := cyl(0.010, a.distance_to(b), Color.WHITE, mid, stage2, m_web)
		ln.look_at_from_position(mid, b, Vector3.UP)
		ln.rotate_object_local(Vector3.RIGHT, PI * 0.5)

	# RIGHT: Glowing green UGLY_DRAFT_v0 (SENT • 12:04 PM)
	var right_doc := Node3D.new()
	right_doc.position = Vector3(0.74, 1.50, -0.85)
	stage2.add_child(right_doc)
	box(Vector3(1.62, 1.80, 0.08), Color(0.18, 0.96, 0.62), Vector3(0, 0, -0.02), right_doc, glow_mat(Color(0.18, 0.96, 0.62), 1.35))
	box(Vector3(1.50, 1.68, 0.09), Color(0.06, 0.14, 0.13), Vector3(0, 0, 0), right_doc, unshaded(Color(0.06, 0.14, 0.13)))
	label3d("UGLY_DRAFT
_v0", 66, Color(0.45, 0.98, 1.0), Vector3(0, 0.46, 0.06), right_doc, font_black)
	label3d("SENT", 110, Color(0.24, 1.0, 0.64), Vector3(0, -0.06, 0.06), right_doc, font_black)
	label3d("12:04 PM", 70, Color(0.76, 1.0, 0.88), Vector3(0, -0.48, 0.06), right_doc, font_bold)
	omni(Color(0.22, 1.0, 0.64), 1.6, 3.8, Vector3(0.98, 1.5, -0.1), false)

	# Tiny 3D spider silently rappelling down from the cobweb onto MASTERPIECE_FINAL
	spider_thread = cyl(0.006, 0.01, Color(0.82, 0.84, 0.90), Vector3(-0.98, 2.28, -0.74), stage2, m_web)
	spider_node = Node3D.new()
	spider_node.position = Vector3(-0.98, 2.26, -0.74)
	stage2.add_child(spider_node)
	var m_sp := clay(Color(0.06, 0.06, 0.08), 0.5)
	sph(0.065, Color(0.06, 0.06, 0.08), Vector3.ZERO, spider_node, Vector3(1.0, 0.9, 1.1), m_sp)
	sph(0.018, Color(1.0, 0.25, 0.25), Vector3(-0.022, 0.01, 0.06), spider_node, Vector3.ONE, glow_mat(Color(1.0, 0.25, 0.25), 1.4))
	sph(0.018, Color(1.0, 0.25, 0.25), Vector3(0.022, 0.01, 0.06), spider_node, Vector3.ONE, glow_mat(Color(1.0, 0.25, 0.25), 1.4))

	# Silent comedic visual twist badge popping over UGLY_DRAFT_v0 at 8.45s: CLIENT: "GENIUS! APPROVED"
	client_pop = Node3D.new()
	client_pop.position = Vector3(0.74, 2.38, -0.58)
	client_pop.visible = false
	stage2.add_child(client_pop)
	box(Vector3(1.44, 0.44, 0.05), Color(1.0, 0.82, 0.22), Vector3(0, 0, -0.01), client_pop, glow_mat(Color(1.0, 0.82, 0.22), 1.45))
	box(Vector3(1.36, 0.36, 0.06), Color(0.07, 0.09, 0.14), Vector3.ZERO, client_pop, unshaded(Color(0.07, 0.09, 0.14)))
	label3d("CLIENT: \"GENIUS!\"\nAPPROVED +$2,500", 42, Color(1.0, 0.90, 0.42), Vector3(0, 0, 0.045), client_pop, font_black)

	# Chill cyan Pip hovering happily beside the sent draft
	pip2 = PipRig.new()
	pip2.build(0.68)
	pip2.position = Vector3(0.74, 0.54, 0.12)
	stage2.add_child(pip2)
	contact_shadow(0.42, Vector3(0.74, 0.01, 0.12), stage2, 0.35)

func build_hud() -> void:
	build_series_tag("DDD // PIP", Color(0.65, 0.92, 1.0, 0.55))

	hook_card = Panel.new()
	var hsb := StyleBoxFlat.new()
	hsb.bg_color = Color(0.07, 0.08, 0.14, 0.95)
	hsb.border_color = Color(1.0, 0.72, 0.24, 0.95)
	hsb.set_border_width_all(5)
	hsb.set_corner_radius_all(26)
	hook_card.add_theme_stylebox_override("panel", hsb)
	hook_card.size = Vector2(888, 152)
	hook_card.position = Vector2(56, 118)
	ui.add_child(hook_card)
	var h1 := mk_label("Make it perfect", 46, Color(0.98, 0.98, 1.0), Vector2(0, 14), font_black)
	h1.size = Vector2(888, 56)
	h1.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h1)
	var h2 := mk_label("OR DON'T START.", 50, Color(1.0, 0.34, 0.36), Vector2(0, 74), font_black)
	h2.size = Vector2(888, 62)
	h2.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hook_card.add_child(h2)

	status_pill = Panel.new()
	status_sb = StyleBoxFlat.new()
	status_sb.bg_color = Color(0.09, 0.09, 0.15, 0.93)
	status_sb.border_color = Color(1.0, 0.30, 0.34, 0.95)
	status_sb.set_border_width_all(4)
	status_sb.set_corner_radius_all(20)
	status_pill.add_theme_stylebox_override("panel", status_sb)
	status_pill.size = Vector2(820, 72)
	status_pill.position = Vector2(90, 292)
	status_pill.pivot_offset = Vector2(410, 36)
	ui.add_child(status_pill)
	status_lbl = mk_label("OVERTHINKING: 100%  •  WORDS: 0", 30, Color(1.0, 0.88, 0.88), Vector2(0, 15), font_black)
	status_lbl.size = Vector2(820, 46)
	status_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status_pill.add_child(status_lbl)

	end_card = Panel.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.06, 0.10, 0.13, 0.96)
	dsb.border_color = Color(0.24, 1.0, 0.64, 0.95)
	dsb.set_border_width_all(5)
	dsb.set_corner_radius_all(26)
	end_card.add_theme_stylebox_override("panel", dsb)
	end_card.size = Vector2(872, 144)
	end_card.position = Vector2(64, 1255)
	end_card.pivot_offset = Vector2(436, 72)
	end_card.visible = false
	ui.add_child(end_card)
	var el := mk_label("UGLY & SENT  >  PERFECT & 0 KB", 40, Color(0.32, 1.0, 0.68), Vector2(0, 46), font_black)
	el.size = Vector2(872, 64)
	el.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_card.add_child(el)

func update_scene(t: float) -> void:
	update_series_tag(t)

	if t < CUT_T:
		stage1.visible = true
		stage2.visible = false
		end_card.visible = false

		if t < 5.0:
			# Beat 1: Overthinking meltdown! Pip inflates crimson, shakes, bubbles pop out
			var ov := ease_io(seg(t, 0.3, 4.6))
			pip1.set_overthink(ov, t)
			pip1.hand_l.position = Vector3(-0.48 - ov * 0.42, -0.10 + sin(t * 24.0) * 0.05 * ov, 0.28)
			pip1.hand_r.position = Vector3(0.48 + ov * 0.42, -0.10 + cos(t * 24.0) * 0.05 * ov, 0.28)
			keyboard_node.visible = false
			done_badge.visible = false
			mono_title_lbl.text = "MASTERPIECE_FINAL"
			mono_title_lbl.modulate = Color(1.0, 0.84, 0.32)
			mono_border_mat.albedo_color = Color(1.0, 0.78, 0.24)
			mono_border_mat.emission = Color(1.0, 0.78, 0.24)
			mono_words_lbl.text = "0 WORDS"
			mono_words_lbl.modulate = Color(1.0, 0.34, 0.36)
			mono_body_lbl.text = "|" if int(t * 2.4) % 2 == 0 else ""
			for b in bubbles:
				var bn: Node3D = b["node"]
				var t0: float = b["t0"]
				bn.visible = t >= t0
				if bn.visible:
					var u := back_out(seg(t, t0, t0 + 0.28))
					bn.scale = Vector3.ONE * u
					bn.position = b["base"] + Vector3(0, sin(t * 4.5 + t0) * 0.04, 0)
			status_lbl.text = "OVERTHINKING: %d%%  •  WORDS: 0" % int(lerpf(25.0, 100.0, ov))
			status_sb.border_color = Color(1.0, 0.28, 0.32, 0.95)
		else:
			# Beat 2: 5.0s angry slap -> swaps to UGLY_DRAFT_v0 -> instant chill cyan -> blur typing!
			for b in bubbles:
				b["node"].visible = false
			var snap_cool := ease_out(seg(t, 5.0, 5.32))
			pip1.set_overthink(1.0 - snap_cool, t)
			# Slap punch at 5.0-5.22s, then rapid blur typing at 5.3-7.3s
			if t < 5.32:
				var sl := sin(seg(t, 5.0, 5.32) * PI)
				pip1.hand_r.position = Vector3(0.45 - sl * 0.25, 0.22 + sl * 0.55, 0.24 - sl * 0.50)
				pip1.hand_l.position = Vector3(-0.48, -0.16, 0.24)
				keyboard_node.visible = false
			else:
				keyboard_node.visible = true
				var typing := t < 7.35
				var spd := 48.0 if typing else 3.0
				var amp := 0.08 if typing else 0.015
				pip1.hand_l.position = Vector3(-0.22 + sin(t * spd) * 0.06, -0.20 + absf(sin(t * spd)) * amp, 0.36)
				pip1.hand_r.position = Vector3(0.22 + cos(t * spd) * 0.06, -0.20 + absf(cos(t * spd)) * amp, 0.36)

			# Monolith switches to friendly cyan UGLY_DRAFT_v0
			mono_title_lbl.text = "UGLY_DRAFT_v0"
			mono_title_lbl.modulate = Color(0.38, 0.96, 1.0)
			mono_border_mat.albedo_color = Color(0.22, 0.90, 1.0)
			mono_border_mat.emission = Color(0.22, 0.90, 1.0)
			var w_prog := ease_io(seg(t, 5.30, 7.30))
			var words := int(round(w_prog * 412.0))
			mono_words_lbl.text = "%d WORDS" % words
			mono_words_lbl.modulate = Color(0.32, 1.0, 0.68)
			mono_body_lbl.text = "blah blah ship it..." if words > 40 else "..."
			monolith.position.y = 1.62 + spring(t, 5.05, 14.0, 9.0) * 0.14

			if t >= 7.35:
				done_badge.visible = true
				var du := back_out(seg(t, 7.35, 7.62))
				done_badge.scale = Vector3.ONE * du
			else:
				done_badge.visible = false

			status_lbl.text = "TITLE: UGLY_DRAFT_v0  •  %d WORDS" % words
			status_sb.border_color = Color(0.24, 0.96, 0.72, 0.95)

		if t < 3.25:
			hook_card.visible = true
			hook_card.modulate.a = 1.0 - ease_in(seg(t, 2.95, 3.25))
			status_pill.position.y = 292.0
		else:
			hook_card.visible = false
			status_pill.position.y = lerpf(292.0, 134.0, ease_io(seg(t, 3.25, 3.65)))

		var shake := Vector3.ZERO
		if t >= 4.98 and t < 5.25:
			var sh := (1.0 - seg(t, 4.98, 5.25)) * 0.08
			shake = Vector3(sin(t * 90.0) * sh, cos(t * 85.0) * sh, 0)
		var shots := [
			{"t": 0.0, "pos": Vector3(0.0, 1.48, 4.65), "target": Vector3(0.0, 1.30, -0.45), "fov": 48.0},
			{"t": 4.9, "pos": Vector3(0.0, 1.48, 4.45), "target": Vector3(0.0, 1.34, -0.45), "fov": 47.0},
			{"t": 5.3, "pos": Vector3(0.0, 1.46, 4.55), "target": Vector3(0.0, 1.30, -0.45), "fov": 48.0},
			{"t": 7.9, "pos": Vector3(0.0, 1.46, 4.35), "target": Vector3(0.0, 1.30, -0.45), "fov": 47.0},
		]
		shot_cam(t, shots, shake)
	else:
		# Beat 3: Silent split-stage comparison (7.90-10.5s)
		stage1.visible = false
		stage2.visible = true
		hook_card.visible = false
		status_pill.visible = true
		status_pill.position.y = 134.0
		status_lbl.text = "47 DAYS LATER..."
		status_sb.border_color = Color(0.32, 1.0, 0.68, 0.95)

		end_card.visible = false
		pip2.set_overthink(0.0, t)
		# Spider slowly rappels down over 0 KB MASTERPIECE_FINAL
		var sp_u := ease_io(seg(t, 8.0, 9.8))
		var sp_y := lerpf(2.26, 1.48, sp_u)
		spider_node.position = Vector3(-0.98 + sin(t * 3.5) * 0.02, sp_y, -0.74)
		var th_len := maxf(0.02, 2.28 - sp_y)
		spider_thread.scale.y = th_len / 0.01
		spider_thread.position = Vector3(-0.98, 2.28 - th_len * 0.5, -0.74)

		# Silent comedic escalation at 8.45s: CLIENT "GENIUS! APPROVED +$2,500" pops on -> Pip freezes wide-eyed!
		if t >= 8.45:
			client_pop.visible = true
			var cu := back_out(seg(t, 8.45, 8.78))
			client_pop.scale = Vector3.ONE * cu
			pip2.lid_l.position.y = 0.145
			pip2.lid_r.position.y = 0.145
			pip2.hand_r.position = Vector3(0.52, 0.22, 0.28)
			pip2.hand_l.position = Vector3(-0.52, 0.22, 0.28)
		else:
			client_pop.visible = false
			pip2.hand_r.position = Vector3(0.52, 0.14 + sin(t * 9.0) * 0.06, 0.24)
			pip2.hand_l.position = Vector3(-0.48, -0.14, 0.24)

		var shots2 := [
			{"t": CUT_T, "pos": Vector3(0.0, 1.38, 5.75), "target": Vector3(0.0, 1.22, -0.65), "fov": 48.0, "cut": true},
			{"t": 10.5,  "pos": Vector3(0.0, 1.36, 5.55), "target": Vector3(0.0, 1.22, -0.65), "fov": 47.0},
		]
		shot_cam(t, shots2)

func _process(_d: float) -> void:
	var t := frame / FPS
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * FPS)):
		get_tree().quit()
