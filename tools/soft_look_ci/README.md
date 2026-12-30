# Soft look for Godot (Bloodshot-like calm light, CPU only)

Rebuild of godot_09_physics_todo with a calmer, path-traced-style look. Nothing here changes
/workspace/demotivation or /workspace/bloodshot_test.

## Render
    ./render_soft.sh out/godot_09_soft_look.mp4            # Forward+ on llvmpipe (default)
    ./render_soft.sh out/compat.mp4 gl_compatibility       # brighter, weaker shadows

Needs Godot 4.8, xvfb, mesa-vulkan-drivers (llvmpipe) for Forward+, ffmpeg, numpy.
If class names are not found on a fresh copy, run: godot --headless --path project --import

## Reusable look files (project/look/)
- soft_environment.gd  background, ambient, filmic tonemap, SSAO, gentle glow, grading
- soft_lighting.gd     soft key (PCSS on Forward+), sky fill, ring of coloured bounce lights
- soft_materials.gd    matte floor, satin balls (slight clearcoat), soft glow, blob-shadow texture
- soft_meshes.gd       smooth ring wall (192 segments) and curved burst segments
- soft_palette.gd      calm()/lift() colour helpers

Episode: project/episodes/godot_09_soft.gd (writes an event log with -- --events=FILE)
Audio: audio/soft_mix.py (CC0 foley from /workspace/demotivation/sfx/foley, synced to that log)

## What creates the Bloodshot feeling
Bloodshot path-traces 16 samples, 4 bounces, two large area lights, and denoises. That gives
wide soft shadows, light spilling from the ring onto the floor, smooth falloff, and muted
surfaces because nothing is self-lit. Godot's old version used emissive neon balls, a hard
directional shadow, grid lines and saturated colours.

## What mattered
- Turning emission way down on balls and ring, and lighting them instead. Biggest single change.
- Removing the floor grid and guide circles; matte floor.
- Forward+ PCSS soft shadows (light_angular_distance) plus SSAO for contact darkening.
- Wide gradient blob shadows under each ball, offset away from the key, because cast shadows alone are faint.
- Satin balls with a small highlight so they still read as spheres (Bloodshot's look flat).
- Smooth ring mesh. Note: generated ring walls were back-face culled until cull was disabled,
  which made the ring look like a flat ribbon.
- Filmic tonemap with white point 6, slight saturation reduction.

## What did not matter much
- SDFGI and SSIL: little visible change here, and SDFGI roughly doubled frame cost.
- SSAO alone on the old scene: almost no visible change.
- 1.5x supersampling: tiny difference, about 1.6x render time.
- Compatibility renderer: runs, but came out noticeably brighter and flatter with this setup.

## Other changes
- Real equal-mass ball-to-ball collisions (the old sim let balls pass through each other).
  Closest pair distance over the clip: 0.2875 vs diameter 0.29.
- Same text, counter logic, burst time (7.85 s) and end card as the original.
