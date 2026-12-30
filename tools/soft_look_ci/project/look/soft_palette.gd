extends RefCounted
class_name SoftPalette
# Colour grading helpers for the "soft look".
# Bloodshot's path tracer lights the scene in linear light and its balls read muted because
# the albedo is lit, not self-lit. We keep hues but pull saturation toward a calm pastel,
# and never let a surface be brighter than its lit colour (no neon emission).

static func calm(c: Color, sat_mul := 0.72, val_mul := 0.92) -> Color:
	var h := c.h
	var s := clampf(c.s * sat_mul, 0.0, 1.0)
	var v := clampf(c.v * val_mul, 0.0, 1.0)
	return Color.from_hsv(h, s, v)

static func lift(c: Color, amount := 0.25) -> Color:
	return c.lerp(Color(1, 1, 1), amount)
