extends "res://kit/kit.gd"
# godot_05_five_min_snooze: upgraded Godot version of "The 5-Minute Snooze".
# Alarm already blaring at 0.0s, 6:00 -> 9:47 dawn-to-noon sweep, phone: BOSS: 14 MISSED / HR: QUICK CHAT?,
# blanket over head, deadpan final snooze slap from under the blanket. Zero dialogue.

const BlobRig := preload("res://kit/blob.gd")
const TOTAL := 8.6
var frame := 0

var blob: Node3D
var blanket: Node3D
var blanket_top: Node3D
var clock: Node3D
var clock_lbl: Label3D
var clock_body: MeshInstance3D
var snooze_btn: MeshInstance3D
var bells: Node3D
var phone: Node3D
var phone_lbl: Label3D
var notif1: Node3D
var notif2: Node3D
var arm_slap: Node3D
var window_glass: MeshInstance3D
var sun_disc: MeshInstance3D
var rays: MeshInstance3D
var red_glow: OmniLight3D
var zzz: Array = []

# slap times and the clock reading after each slap
const SLAPS := [0.35, 1.25, 2.05, 2.80, 3.50, 7.55]
const TIMES := ["6:00", "6:10", "7:00", "7:55", "8:40", "9:47"]

func _ready() -> void:
	load_kit_fonts()
	build_world(Color(0.05, 0.05, 0.09), Color(0.45, 0.48, 0.70), 0.35, 0.95)
	build_light_rig(Color(1.0, 0.55, 0.40), 0.55, Vector3(-30, -35, 0), Color(0.55, 0.68, 1.0), 0.55, Vector3(-15, 150, 0), Color(0.8, 0.7, 0.8), 0.25)
	build_room()
	build_series_tag("DDD // BLOB", Color(0.95, 0.95, 0.98, 0.55))
	make_camera()
	update_scene(0.0)

func build_room() -> void:
	box(Vector3(10, 6, 0.1), Color(0.20, 0.21, 0.32), Vector3(0, 3.0, -1.9))
	box(Vector3(10, 0.1, 8), Color(0.24, 0.19, 0.17), Vector3(0, -0.05, 0))
	box(Vector3(10, 0.12, 0.04), Color(0.28, 0.26, 0.34), Vector3(0, 0.06, -1.83))
	# window on the left wall area, behind
	box(Vector3(1.25, 1.55, 0.06), Color(0.12, 0.11, 0.15), Vector3(-1.15, 2.35, -1.82))
	window_glass = box(Vector3(1.10, 1.40, 0.02), Color(0.10, 0.13, 0.30), Vector3(-1.15, 2.35, -1.78), null, glow_mat(Color(0.10, 0.13, 0.30), 0.6))
	sun_disc = sph(0.16, Color(1.0, 0.6, 0.35), Vector3(-1.15, 1.85, -1.76), null, Vector3(1, 1, 0.08), glow_mat(Color(1.0, 0.62, 0.36), 1.0))
	box(Vector3(0.035, 1.40, 0.03), Color(0.12, 0.11, 0.15), Vector3(-1.15, 2.35, -1.74))
	box(Vector3(1.10, 0.035, 0.03), Color(0.12, 0.11, 0.15), Vector3(-1.15, 2.35, -1.74))
	# sun patch / rays on the floor-wall (appears as morning arrives)
	rays = box(Vector3(1.4, 1.6, 0.012), Color(1.0, 0.85, 0.55, 0.0), Vector3(0.2, 1.2, -1.835), null, unshaded(Color(1.0, 0.86, 0.55, 0.0)))

	# bed
	box(Vector3(2.7, 1.25, 0.12), Color(0.32, 0.22, 0.17), Vector3(-0.05, 0.62, -1.05))
	box(Vector3(2.7, 0.42, 2.0), Color(0.36, 0.26, 0.20), Vector3(-0.05, 0.21, -0.02))
	box(Vector3(2.6, 0.22, 1.95), Color(0.82, 0.82, 0.86), Vector3(-0.05, 0.52, -0.02))
	sph(0.5, Color(0.90, 0.90, 0.93), Vector3(-0.25, 0.84, -0.80), null, Vector3(1.45, 0.52, 0.42))

	# blob lying in bed: body sits up from pillow, we see head and shoulders
	blob = BlobRig.new(); blob.position = Vector3(-0.25, 0.40, -0.42); add_child(blob)
	blob.build(C_BLOB, 0.56, false, false)

	# blanket over the lower body
	blanket = Node3D.new(); add_child(blanket)
	sph(0.9, Color(0.38, 0.44, 0.64), Vector3(-0.05, 0.52, 0.42), blanket, Vector3(1.42, 0.34, 0.78), fabric(Color(0.38, 0.44, 0.64)))
	box(Vector3(2.4, 0.07, 0.46), Color(0.47, 0.53, 0.73), Vector3(-0.05, 0.80, 0.42), blanket)
	# blanket that gets pulled over the head (hidden until the end)
	blanket_top = Node3D.new(); add_child(blanket_top)
	sph(0.95, Color(0.40, 0.46, 0.66), Vector3(-0.25, 1.25, -0.05), blanket_top, Vector3(1.05, 0.62, 0.75), fabric(Color(0.40, 0.46, 0.66)))
	blanket_top.visible = false

	# nightstand on the right with alarm clock and phone
	box(Vector3(1.55, 0.66, 0.62), Color(0.32, 0.22, 0.17), Vector3(1.55, 0.33, -0.42))
	contact_shadow(0.5, Vector3(1.42, 0.0, -0.1), null, 0.3, Vector3(1.0, 1, 0.8))
	clock = Node3D.new(); clock.position = Vector3(1.12, 0.66, -0.62); clock.scale = Vector3(1.25, 1.25, 1.25); add_child(clock)
	clock_body = box(Vector3(0.70, 0.40, 0.26), Color(0.90, 0.88, 0.82), Vector3(0, 0.24, 0), clock, gloss(Color(0.90, 0.88, 0.82), 0.35))
	box(Vector3(0.60, 0.30, 0.02), Color(0.08, 0.08, 0.10), Vector3(0, 0.24, 0.135), clock, gloss(Color(0.08, 0.08, 0.10), 0.2))
	clock_lbl = label3d("6:00", 110, Color(1.0, 0.32, 0.26), Vector3(0, 0.24, 0.15), clock, font_black)
	snooze_btn = box(Vector3(0.34, 0.07, 0.16), Color(0.86, 0.24, 0.20), Vector3(0, 0.47, 0.0), clock, gloss(Color(0.86, 0.24, 0.20), 0.3))
	bells = Node3D.new(); clock.add_child(bells)
	for sx in [-1, 1]:
		var bell := sph(0.10, Color(0.78, 0.79, 0.83), Vector3(sx * 0.27, 0.47, -0.02), bells, Vector3(1.1, 0.7, 0.9), gloss(Color(0.78, 0.79, 0.83), 0.22))
		box(Vector3(0.05, 0.08, 0.08), Color(0.25, 0.22, 0.20), Vector3(sx * 0.24, 0.03, 0.0), clock)
	red_glow = OmniLight3D.new()
	red_glow.light_color = Color(1.0, 0.25, 0.18)
	red_glow.light_energy = 1.2
	red_glow.omni_range = 2.2
	red_glow.position = Vector3(1.12, 0.98, -0.25)
	add_child(red_glow)

	# phone lying flat-ish, propped, screen toward camera, in front of nightstand right of clock
	phone = Node3D.new(); phone.position = Vector3(1.80, 1.08, -0.22); phone.scale = Vector3(0.86, 0.86, 0.86); phone.rotation_degrees.x = -8; add_child(phone)
	box(Vector3(0.62, 1.12, 0.035), Color(0.07, 0.07, 0.09), Vector3.ZERO, phone, gloss(Color(0.07, 0.07, 0.09), 0.25))
	box(Vector3(0.57, 1.06, 0.005), Color(0.10, 0.11, 0.16), Vector3(0, 0, 0.02), phone, glow_mat(Color(0.10, 0.11, 0.16), 0.5))
	phone_lbl = label3d("6:00", 64, Color(0.92, 0.93, 0.96), Vector3(0, 0.40, 0.026), phone, font_black)
	notif1 = _notif("BOSS", "14 MISSED", 0.08, Color(0.95, 0.36, 0.30))
	notif2 = _notif("HR", "QUICK CHAT?", -0.20, Color(0.98, 0.72, 0.25))
	notif1.visible = false
	notif2.visible = false

	# slap arm: a blob arm that comes from the bed to the snooze button
	arm_slap = Node3D.new(); add_child(arm_slap)
	var limb := capsule(0.085, 0.62, C_BLOB.darkened(0.03), Vector3(0, -0.26, 0), arm_slap)
	var hand := sph(0.12, C_BLOB.darkened(0.03), Vector3(0, -0.56, 0), arm_slap, Vector3(1.0, 0.85, 0.95))
	arm_slap.visible = false

	# floating Zzz while asleep between slaps (small, subtle)
	for i in 3:
		var z := label3d("z", 60 + i * 18, Color(0.85, 0.88, 1.0, 0.8), Vector3(0.25 + i * 0.12, 1.6 + i * 0.15, -0.2), self, font_round)
		z.visible = false
		zzz.append(z)

func _notif(from: String, body: String, y: float, accent: Color) -> Node3D:
	var n := Node3D.new(); n.position = Vector3(0, y, 0.03); phone.add_child(n)
	var card := box(Vector3(0.54, 0.24, 0.006), Color(0.94, 0.94, 0.96), Vector3.ZERO, n, unshaded(Color(0.94, 0.94, 0.96)))
	box(Vector3(0.03, 0.24, 0.004), accent, Vector3(-0.255, 0, 0.004), n, unshaded(accent))
	label3d(from, 40, Color(0.35, 0.35, 0.40), Vector3(0.015, 0.058, 0.008), n, font_bold)
	label3d(body, 33, C_INK, Vector3(0.012, -0.052, 0.008), n, font_black)
	return n

func clock_time(t: float) -> String:
	var s := "6:00"
	for i in SLAPS.size():
		if t >= SLAPS[i] + 0.08:
			s = TIMES[i + 1] if i + 1 < TIMES.size() else "9:52"
	if t >= SLAPS[5] + 0.08: s = "9:52"
	return s

func slap_pulse(t: float) -> float:
	var p := 0.0
	for st in SLAPS:
		if t >= st - 0.18 and t <= st + 0.22:
			p = maxf(p, sin(seg(t, st - 0.18, st + 0.22) * PI))
	return p

func update_scene(t: float) -> void:
	update_series_tag(t)
	var day := ease_io(seg(t, 0.6, 4.3))  # dawn -> noon
	# ---- light sweep ----
	var key: DirectionalLight3D = lights["key"]
	key.light_color = Color(1.0, 0.42, 0.30).lerp(Color(1.0, 0.95, 0.86), day)
	key.light_energy = lerpf(0.45, 1.45, day)
	key.rotation_degrees = Vector3(lerpf(-12, -48, day), -35, 0)
	var rim: DirectionalLight3D = lights["rim"]
	rim.light_energy = lerpf(0.45, 0.8, day)
	env.ambient_light_energy = lerpf(0.22, 0.62, day)
	env.ambient_light_color = Color(0.40, 0.42, 0.70).lerp(Color(0.85, 0.86, 0.90), day)
	env.background_color = Color(0.04, 0.04, 0.08)
	var wc: Color = Color(0.08, 0.10, 0.26).lerp(Color(0.62, 0.80, 0.98), day)
	window_glass.material_override = glow_mat(wc, lerpf(0.5, 1.0, day))
	sun_disc.position.y = lerpf(1.80, 2.75, day)
	sun_disc.material_override = glow_mat(Color(1.0, 0.55, 0.32).lerp(Color(1.0, 0.96, 0.80), day), 1.0)
	rays.material_override = unshaded(Color(1.0, 0.86, 0.55, 0.22 * day))

	# ---- clock ----
	clock_lbl.text = clock_time(t)
	if phone_lbl: phone_lbl.text = clock_time(t)
	var ringing := true
	for i in SLAPS.size():
		if t >= SLAPS[i] and t < SLAPS[i] + 0.55:
			ringing = false
	if t >= 4.25 and t < 5.9: ringing = false
	var shake := sin(t * 70.0) if ringing else 0.0
	clock.position.x = 1.12 + shake * 0.012
	clock.rotation_degrees.z = shake * 2.0
	bells.position.y = absf(shake) * 0.012
	red_glow.light_energy = (0.9 + 0.6 * absf(sin(t * 9.0))) if ringing else 0.15
	clock_lbl.modulate = Color(1.0, 0.32, 0.26) if ringing else Color(1.0, 0.62, 0.45)
	var press := slap_pulse(t)
	snooze_btn.position.y = 0.47 - 0.035 * press

	# ---- slap arm ----
	var any_slap := press > 0.01
	arm_slap.visible = any_slap
	if any_slap:
		var from_under := t > 7.0
		var base := Vector3(-0.05, 1.05, 0.05) if not from_under else Vector3(0.15, 0.95, 0.25)
		var target := Vector3(1.12, 1.30, -0.42)
		var k := press
		# hand is at local (0,-0.56,0); put the hand on the button and trail the arm back toward the bed
		var d := (target - base).normalized()
		arm_slap.position = lerp3(base, target, ease_out(k)) - d * 0.56
		arm_slap.rotation = Vector3.ZERO
		arm_slap.quaternion = Quaternion(Vector3(0, -1, 0), d)

	# ---- blob ----
	var b = blob
	var wake := ease_out(seg(t, 4.25, 4.9))         # sits up / eyes open
	var hide := ease_io(seg(t, 6.25, 7.05))         # blanket over head
	var asleep_droop := 0.95
	var droop := lerpf(asleep_droop, 0.05, wake)
	var bl := 0.0
	b.set_lids(droop + 0.05, droop, bl)
	b.look(lerpf(0.0, 0.85, wake) * (1.0 - hide), lerpf(0.0, -0.2, wake))
	b.set_mouth("flat" if wake < 0.5 else "tiny")
	b.set_brows(-0.1, -0.1, 8)
	# jolt on each alarm? subtle squash when slapped
	var sq := press
	b.squash(1.0 + 0.04 * sq, 1.0 - 0.03 * sq)
	b.position.y = 0.40 + 0.10 * wake - 0.05 * hide
	# phone notifications
	var n1 := seg(t, 4.95, 5.2)
	var n2 := seg(t, 5.55, 5.8)
	notif1.visible = t >= 4.95
	notif2.visible = t >= 5.55
	notif1.scale = Vector3.ONE * back_out(n1)
	notif2.scale = Vector3.ONE * back_out(n2)
	var buzz := 0.0
	if (t > 4.95 and t < 5.3) or (t > 5.55 and t < 5.9):
		buzz = sin(t * 90.0) * 0.006
	phone.position.x = 1.80 + buzz
	# eyes widen at notifications
	if t >= 5.0:
		b.look(0.9, -0.25, 1.0 + 0.25 * seg(t, 5.0, 5.4))
	if hide > 0.0:
		b.look(0.0, 0.0, 1.0)

	# blanket over head
	blanket_top.visible = hide > 0.02
	blanket_top.position.y = lerpf(0.9, 0.0, ease_out(hide))
	blanket_top.position.z = lerpf(0.6, 0.0, hide)
	# the lower blanket also rises a bit
	blanket.position.y = 0.12 * hide

	# zzz while sleeping between slaps, before waking
	for i in 3:
		var z: Label3D = zzz[i]
		var on := t > 3.75 and t < 4.25
		z.visible = false

	# ---- camera: start medium, push to clock/phone on notifications, pull back for ending ----
	var shots := [
		{"t": 0.0, "pos": Vector3(0.62, 1.80, 7.9), "target": Vector3(0.62, 1.15, -0.4), "fov": 44.0},
		{"t": 3.9, "pos": Vector3(0.62, 1.76, 7.65), "target": Vector3(0.62, 1.15, -0.4), "fov": 44.0},
		{"t": 4.9, "pos": Vector3(0.80, 1.66, 7.3), "target": Vector3(0.80, 1.08, -0.3), "fov": 42.0, "cut": true},
		{"t": 6.1, "pos": Vector3(0.80, 1.64, 7.15), "target": Vector3(0.80, 1.08, -0.3), "fov": 42.0},
		{"t": 6.3, "pos": Vector3(0.62, 1.80, 7.8), "target": Vector3(0.62, 1.15, -0.4), "fov": 44.0, "cut": true},
		{"t": 8.6, "pos": Vector3(0.62, 1.76, 7.6), "target": Vector3(0.62, 1.15, -0.4), "fov": 44.0},
	]
	var sh := Vector3(shake * 0.004, 0, 0)
	shot_cam(t, shots, sh)

func _process(_d: float) -> void:
	var t := frame / 30.0
	update_scene(t)
	frame += 1
	if frame > int(round(TOTAL * 30.0)):
		get_tree().quit()
