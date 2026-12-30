#!/usr/bin/env bash
# Render godot_09_soft headless on CPU (Forward+ via llvmpipe), build soft foley, mux.
# usage: render_soft.sh OUT.mp4 [renderer]
set -euo pipefail
OUT=${1:?out mp4}; METHOD=${2:-forward_plus}
HERE=$(cd "$(dirname "$0")" && pwd)
G=${GODOT_BIN:-/workspace/silly_eps/godot_pilot/tools/Godot_v4.8-stable_linux.x86_64}
# Fresh copies have no class cache; import registers the look/ class_name scripts.
"$G" --headless --path "$HERE/project" --import > /dev/null 2>&1 || true
FR=$(mktemp -d /tmp/soft_frames_XXXX)
EV=$FR/events.txt
START=$(date +%s.%N)
xvfb-run -a -s '-screen 0 1080x1920x24' "$G" --path "$HERE/project" --write-movie "$FR/f.png" --fixed-fps 30 --disable-vsync \
  --rendering-method "$METHOD" --quit-after 287 -- --episode=godot_09_soft --events="$EV" > "$FR/godot.log" 2>&1
REND=$(date +%s.%N)
if grep -qE 'SCRIPT ERROR|^ERROR' "$FR/godot.log"; then grep -E 'SCRIPT ERROR|^ERROR' "$FR/godot.log" | head -20; echo "godot reported errors"; exit 1; fi
N=$(ls "$FR"/f*.png | wc -l)
echo "frames=$N render_seconds=$(python3 -c "print(round($REND-$START,1))")"
python3 "$HERE/audio/soft_mix.py" "$EV" "$FR/mix.wav" "$(python3 -c "print($N/30)")"
ffmpeg -v error -y -framerate 30 -i "$FR/f%08d.png" -i "$FR/mix.wav" -map 0:v:0 -map 1:a:0 -c:v libx264 -preset slow -crf 17 \
  -profile:v high -pix_fmt yuv420p -r 30 -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest "$OUT"
cp "$EV" "${OUT%.mp4}_events.txt"
rm -rf "$FR"
