extends Node3D
# Expressive Blob rig for the DDD Godot kit.
# Body squash & stretch (volume preserving), asymmetric heavy eyelids with lash lines, eye-dart pupils,
# brows, mouth shapes, and two posable arms with round hands for prop interaction.
# Local space: feet/base at y = 0, face looks toward +Z.

const Kit := preload("res://kit/kit.gd")

var body: MeshInstance3D
var face: Node3D
var eyes: Array = []
var pupils: Array = []
var lids: Array = []
var brows: Array = []
var bags: Array = []
var mouth: MeshInstance3D
var arm_l: Node3D
var arm_r: Node3D
var hand_l: MeshInstance3D
var hand_r: MeshInstance3D
var shadow: Node3D

var skin := Color(0.36, 0.60, 0.77)
var R := 0.56          # body radius
var base_squash := Vector3(1.05, 1.0, 0.94)
var eye_y := 0.30      # eye height above body centre, in body radii
var eye_x := 0.34

func build(p_skin := Color(0.36, 0.60, 0.77), radius := 0.56, with_arms := true, with_shadow := true) -> void:
	skin = p_skin
	R = radius
	var kit := Kit.new()
	body = kit.sph(R, skin, Vector3(0, R * 0.92, 0), self, base_squash, kit.clay(skin, 0.62))
	face = Node3D.new(); add_child(face)
	var lid_col := skin.darkened(0.06)
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var ex := sx * eye_x * R
		var ey := R * 0.92 + eye_y * R
		var ez := R * 0.80
		var e := kit.sph(R * 0.225, Color(0.98, 0.98, 0.97), Vector3(ex, ey, ez), face, Vector3(1, 1.08, 0.42), kit.gloss(Color(0.98, 0.98, 0.97), 0.25))
		eyes.append(e)
		var p := kit.sph(R * 0.105, Kit.new().unshaded(Color(0.08, 0.08, 0.10)).albedo_color, Vector3(ex, ey - R * 0.03, ez + R * 0.085), face, Vector3(1, 1.1, 0.35), kit.unshaded(Color(0.08, 0.08, 0.10)))
		pupils.append(p)
		var bag := kit.sph(R * 0.13, skin.darkened(0.22), Vector3(ex, ey - R * 0.25, ez + R * 0.02), face, Vector3(1.35, 0.32, 0.25))
		bags.append(bag)
		# eyelid: a skin cap that slides down; asymmetric by default (left heavier) for the deadpan look
		var lid := Node3D.new(); face.add_child(lid)
		lid.position = Vector3(ex, ey + R * 0.24, ez + R * 0.075)
		var cap := kit.sph(R * 0.25, lid_col, Vector3.ZERO, lid, Vector3(1.08, 0.62, 0.30), kit.clay(lid_col, 0.62))
		var lash := kit.box(Vector3(R * 0.50, R * 0.035, R * 0.03), Color(0.08, 0.08, 0.10), Vector3(0, -R * 0.13, R * 0.05), lid, kit.unshaded(Color(0.08, 0.08, 0.10)))
		lid.set_meta("cap", cap)
		lids.append(lid)
		var brow := kit.box(Vector3(R * 0.30, R * 0.05, R * 0.04), skin.darkened(0.45), Vector3(ex, ey + R * 0.36, ez + R * 0.05), face)
		brows.append(brow)
	mouth = kit.box(Vector3(R * 0.27, R * 0.04, R * 0.03), Color(0.08, 0.08, 0.10), Vector3(0, R * 0.92 - R * 0.12, R * 0.955), face, kit.unshaded(Color(0.08, 0.08, 0.10)))
	if with_arms:
		arm_l = _arm(-1.0, kit)
		arm_r = _arm(1.0, kit)
		hand_l = arm_l.get_meta("hand")
		hand_r = arm_r.get_meta("hand")
	if with_shadow:
		shadow = kit.contact_shadow(R * 1.25, Vector3(0, 0.0, 0.05), self, 0.36, Vector3(1.1, 1, 0.8))
	kit.free()
	set_lids(0.35, 0.22)
	set_mouth("flat")

func _arm(sx: float, kit) -> Node3D:
	var pivot := Node3D.new()
	pivot.position = Vector3(sx * R * 0.92, R * 0.80, R * 0.10)
	add_child(pivot)
	var upper: MeshInstance3D = kit.capsule(R * 0.17, R * 0.78, skin.darkened(0.03), Vector3(sx * R * 0.10, -R * 0.30, 0), pivot)
	upper.rotation_degrees.z = sx * 18.0
	var hand: MeshInstance3D = kit.sph(R * 0.20, skin.darkened(0.03), Vector3(sx * R * 0.20, -R * 0.64, R * 0.04), pivot, Vector3(1, 0.9, 0.9))
	pivot.set_meta("hand", hand)
	pivot.set_meta("upper", upper)
	return pivot

# sx, sy multipliers on top of the base squash; keeps volume roughly constant if caller passes 1/sqrt.
func squash(sx: float, sy: float) -> void:
	var sz := 1.0 / sqrt(maxf(0.05, sx * sy))
	body.scale = Vector3(base_squash.x * sx, base_squash.y * sy, base_squash.z * sz)
	var k := sy
	face.scale = Vector3(1, 1, 1)
	face.position.y = R * 0.92 * (k - 1.0) * 0.9

# Breathing / idle bob.
func breathe(t: float, amp := 0.018, rate := 1.6) -> void:
	var s := sin(t * rate)
	squash(1.0 + amp * s, 1.0 - amp * s)

# droop: 0 = wide open, 1 = fully shut. Left lid can sit heavier than right.
func set_lids(droop_l: float, droop_r: float, blink := 0.0) -> void:
	var d := [droop_l, droop_r]
	for i in 2:
		var v: float = clampf(maxf(d[i], blink), 0.0, 1.0)
		var lid: Node3D = lids[i]
		var sx := -1.0 if i == 0 else 1.0
		var ey := R * 0.92 + eye_y * R
		lid.position.y = ey + R * (0.30 - 0.50 * v)
		lid.visible = v > 0.03
		# heavy lids tilt slightly inward for a tired, unimpressed look
		lid.rotation_degrees.z = sx * lerpf(-4.0, 10.0, v) * (1.15 if i == 0 else 0.85)

# pupils dart: x,y in -1..1
func look(x: float, y: float, wide := 1.0) -> void:
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var ex := sx * eye_x * R
		var ey := R * 0.92 + eye_y * R
		var p: MeshInstance3D = pupils[i]
		p.position.x = ex + x * R * 0.075
		p.position.y = ey - R * 0.03 + y * R * 0.07
		p.scale = Vector3(wide, wide * 1.1, 0.35)

func set_brows(raise_l: float, raise_r: float, tilt := 0.0) -> void:
	for i in 2:
		var sx := -1.0 if i == 0 else 1.0
		var ex := sx * eye_x * R
		var ey := R * 0.92 + eye_y * R
		var b: MeshInstance3D = brows[i]
		b.position.y = ey + R * 0.36 + (raise_l if i == 0 else raise_r) * R * 0.12
		b.rotation_degrees.z = sx * tilt

func set_mouth(kind: String) -> void:
	match kind:
		"flat": mouth.scale = Vector3(1, 1, 1); mouth.rotation_degrees.z = 0
		"frown": mouth.scale = Vector3(0.9, 1, 1); mouth.rotation_degrees.z = 0
		"o": mouth.scale = Vector3(0.45, 3.2, 1)
		"grimace": mouth.scale = Vector3(1.3, 1.8, 1)
		"smile": mouth.scale = Vector3(1.25, 1.2, 1)
		"tiny": mouth.scale = Vector3(0.5, 1, 1)
		_: mouth.scale = Vector3(1, 1, 1)

# Pose an arm: swing around Z (degrees, positive lifts outward) and X (degrees, positive reaches forward).
func pose_arm(side: int, swing_z: float, reach_x := 0.0) -> void:
	var a: Node3D = arm_l if side < 0 else arm_r
	if a == null: return
	a.rotation_degrees.z = swing_z
	a.rotation_degrees.x = reach_x

func hand_world(side: int) -> Vector3:
	var h: MeshInstance3D = hand_l if side < 0 else hand_r
	return h.global_position
