extends RefCounted
class_name SoftMeshes
# Smooth ring wall built as one mesh (no visible facets), plus a segmented version for the burst.

# Annular wall: inner radius ri, outer radius ro, height h, centred vertically on y=0.
static func ring_wall(ri: float, ro: float, h: float, segs := 192) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var y0 := -h * 0.5
	var y1 := h * 0.5
	for i in segs:
		var a0 := TAU * float(i) / float(segs)
		var a1 := TAU * float(i + 1) / float(segs)
		var o0 := Vector3(cos(a0), 0, sin(a0))
		var o1 := Vector3(cos(a1), 0, sin(a1))
		# outer wall
		_quad(st, o0 * ro + Vector3(0, y0, 0), o1 * ro + Vector3(0, y0, 0), o1 * ro + Vector3(0, y1, 0), o0 * ro + Vector3(0, y1, 0), o0, o1, false)
		# inner wall (normals point inward)
		_quad(st, o0 * ri + Vector3(0, y0, 0), o1 * ri + Vector3(0, y0, 0), o1 * ri + Vector3(0, y1, 0), o0 * ri + Vector3(0, y1, 0), -o0, -o1, true)
		# top
		_quad_n(st, o0 * ri + Vector3(0, y1, 0), o1 * ri + Vector3(0, y1, 0), o1 * ro + Vector3(0, y1, 0), o0 * ro + Vector3(0, y1, 0), Vector3.UP)
	return st.commit()

static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, flip: bool) -> void:
	var tris := [[a, na], [b, nb], [c, nb], [a, na], [c, nb], [d, na]]
	if flip:
		tris = [[a, na], [c, nb], [b, nb], [a, na], [d, na], [c, nb]]
	for t in tris:
		st.set_normal(t[1])
		st.add_vertex(t[0])

static func _quad_n(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
	for v in [a, b, c, a, c, d]:
		st.set_normal(n)
		st.add_vertex(v)

# One curved ring segment spanning angle [a0, a1], in local space centred on its own mid angle,
# so it can be placed and flown outward like the old box segments.
static func ring_segment(ri: float, ro: float, h: float, a0: float, a1: float, steps := 12) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var am := (a0 + a1) * 0.5
	var rc := (ri + ro) * 0.5
	var centre := Vector3(cos(am) * rc, 0, sin(am) * rc)
	var y0 := -h * 0.5
	var y1 := h * 0.5
	var pts: Array = []
	for i in steps + 1:
		var a := lerpf(a0, a1, float(i) / float(steps))
		pts.append(a)
	for i in steps:
		var b0: float = pts[i]
		var b1: float = pts[i + 1]
		var o0 := Vector3(cos(b0), 0, sin(b0))
		var o1 := Vector3(cos(b1), 0, sin(b1))
		_quad(st, o0 * ro + Vector3(0, y0, 0) - centre, o1 * ro + Vector3(0, y0, 0) - centre, o1 * ro + Vector3(0, y1, 0) - centre, o0 * ro + Vector3(0, y1, 0) - centre, o0, o1, false)
		_quad(st, o0 * ri + Vector3(0, y0, 0) - centre, o1 * ri + Vector3(0, y0, 0) - centre, o1 * ri + Vector3(0, y1, 0) - centre, o0 * ri + Vector3(0, y1, 0) - centre, -o0, -o1, true)
		_quad_n(st, o0 * ri + Vector3(0, y1, 0) - centre, o1 * ri + Vector3(0, y1, 0) - centre, o1 * ro + Vector3(0, y1, 0) - centre, o0 * ro + Vector3(0, y1, 0) - centre, Vector3.UP)
	# end caps
	for e in [[a0, -1.0], [a1, 1.0]]:
		var a: float = e[0]
		var sgn: float = e[1]
		var tng := Vector3(-sin(a), 0, cos(a)) * sgn
		var o := Vector3(cos(a), 0, sin(a))
		var p0 := o * ri + Vector3(0, y0, 0) - centre
		var p1 := o * ro + Vector3(0, y0, 0) - centre
		var p2 := o * ro + Vector3(0, y1, 0) - centre
		var p3 := o * ri + Vector3(0, y1, 0) - centre
		var order := [p0, p1, p2, p0, p2, p3] if sgn > 0.0 else [p0, p2, p1, p0, p3, p2]
		for v in order:
			st.set_normal(tng)
			st.add_vertex(v)
	return st.commit()
