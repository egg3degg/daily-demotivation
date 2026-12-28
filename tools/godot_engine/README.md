# DDD Godot 4.8 engine

Headless, CPU-only, $0 rendering of Daily Dose of Demotivation shorts with Godot 4.8 (Compatibility renderer via xvfb + llvmpipe).

## Layout
- `project/` Godot project. `main.gd` dispatches `-- --episode=<id>` to `project/episodes/<id>.gd`.
- `project/kit/kit.gd` visual kit: easing, clay / matte-gloss / fabric materials, mesh builders, multi-light rig
  (warm key with soft shadows + cool rim + bounce), soft contact-shadow discs, Label3D text that is never mirrored
  (labels are yawed toward the camera, never negative-scaled), HUD helpers, first-second `DDD // BLOB` series tag,
  and a shot-based camera (hard cuts, eased dollies, shake).
- `project/kit/blob.gd` expressive Blob rig: volume-preserving squash & stretch, asymmetric heavy eyelids, eye-dart
  pupils, brows, mouth shapes, posable arms and hands.
- `audio/build_audio.py` procedural foley / SFX + room tone (no music, no samples), mastered to -14 LUFS, <= -1.4 dBTP.
- `render_episode.py` xvfb-run + Godot `--write-movie` PNG frames -> audio -> ffmpeg H.264/AAC mux.

## Render
```bash
python3 tools/godot_engine/render_episode.py godot_04_loading_life --out out/godot_04_loading_life.mp4
python3 tools/blind_qa.py out/godot_04_loading_life.mp4
```
Set `GODOT_BIN` if the Godot 4.8 binary is not at the default box path.

## Cloud
`.github/workflows/godot_render.yml`: manual `workflow_dispatch` with an episode id renders on a free Ubuntu runner,
checks loudness, runs blind QA when `GEMINI_API_KEY` is set, and uploads the MP4 as an artifact. `queue=true` only
packages a queue-ready folder in the artifact; it never commits. The weekly schedule is a report-only refill check
unless the repo variable `GODOT_SCHEDULED_RENDER` is `true`.

## Episodes
- `godot_04_loading_life`: split-screen "SUNDAY, 11 PM ME" (motivation 100%) vs "MONDAY, 8 AM ME" (alarm, motivation 3%, blanket wins).
- `godot_05_five_min_snooze`: The 5-Minute Snooze. Alarm at 0.0s, 6:00 -> 9:47 light sweep, phone "BOSS: 14 MISSED" / "HR: QUICK CHAT?", blanket over head, final snooze slap from under the blanket.
