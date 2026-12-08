#!/usr/bin/env bash
# Installs reviewed Claude Code skills into a project's .claude/skills folder,
# pinned to the exact commits that were reviewed on 2026-12-08 (diagram-design and Herk Edit Kit added the same day).
# No plugins, no hooks, no global installs, no browser-cookie access.
# Usage: bash scripts/install_skills.sh .   (SKIP_HERK=1 to skip the Herk Edit Kit workspace)
set -euo pipefail

REPO="${1:?pass the youtube_pipeline folder}"
REPO="$(cd "$REPO" && pwd)"
DEST="$REPO/.claude/skills"
SRC="$HOME/.local/share/video-skills-src"
mkdir -p "$DEST" "$SRC"

pin() {  # owner/repo sha -> extracted dir (no git needed: pinned GitHub archive)
  local dir="$SRC/${1//\//_}-$2"
  if [ ! -d "$dir" ]; then
    rm -rf "$dir.tmp"; mkdir -p "$dir.tmp"
    if ! curl -fsSL "https://codeload.github.com/$1/tar.gz/$2" | tar -xz -C "$dir.tmp" --strip-components 1; then
      echo "download failed for $1@$2" >&2; rm -rf "$dir.tmp"; return 1
    fi
    mv "$dir.tmp" "$dir"
  fi
  echo "$dir"
}

copy() {  # src dest [rsync excludes...]
  local s="$1" d="$2"; shift 2
  rm -rf "$d"; mkdir -p "$d"
  rsync -a --exclude .git --exclude .github "$@" "$s/" "$d/"
}

# 1. Humanizer: plain instructions, no code runs.
H=$(pin blader/humanizer a32f24407364c74c812b43c15926d638bee1e072)
copy "$H" "$DEST/humanizer" --exclude scripts

# 2. last30days: research engine (Python). Copied as a plain skill, so its
#    plugin Stop hook is NOT installed. Browser cookies stay off.
L=$(pin mvanhorn/last30days-skill 7b4eb89f74979945734c6c8601ef25f78e5ce476)
copy "$L/skills/last30days" "$DEST/last30days"
mkdir -p "$HOME/.config/last30days"
CFG="$HOME/.config/last30days/.env"
touch "$CFG"; chmod 600 "$CFG"
grep -q '^FROM_BROWSER=' "$CFG" || echo 'FROM_BROWSER=off' >> "$CFG"
grep -q '^BROWSER_CONSENT=' "$CFG" || echo 'BROWSER_CONSENT=false' >> "$CFG"
grep -q '^LAST30DAYS_AUTO_CAPTURE=' "$CFG" || echo 'LAST30DAYS_AUTO_CAPTURE=off' >> "$CFG"
grep -q '^LAST30DAYS_MEMORY_DIR=' "$CFG" || echo "LAST30DAYS_MEMORY_DIR=$REPO/research" >> "$CFG"

# 3. ffmpeg-skill: local FFmpeg editing tools, Python stdlib only.
F=$(pin kajisho5/ffmpeg-skill f282621d55f25e8ded02afb369e7b996918b6854)
copy "$F" "$DEST/ffmpeg-skill" --exclude .claude --exclude skills --exclude demos \
  --exclude examples --exclude evals --exclude fuzz --exclude benchmarks --exclude site \
  --exclude brand --exclude tests --exclude '.clusterfuzzlite' --exclude '*.mp4' --exclude '*.gif'

# 4. Remotion: official skills (instructions only) for code-built videos.
R=$(pin remotion-dev/skills 95b307d6c8b2de01548b5c8f8a1e396c18c83bbd)
for s in "$R"/skills/*/; do copy "$s" "$DEST/$(basename "$s")"; done

# 5. rea-video: breaks down reference videos shot by shot. CLI goes in its own venv.
V=$(pin JuneYaooo/rea-video 658aa6952c7118139d9d50789a7e78381a2c8556)
copy "$V/skills/rea-video" "$DEST/rea-video"
PY=""
for c in python3.12 python3.13 python3.11 python3.14 python3; do
  command -v "$c" >/dev/null && "$c" -c 'import sys;sys.exit(not((3,10)<=sys.version_info[:2]<=(3,14)))' && { PY="$c"; break; }
done
if [ -n "$PY" ]; then
  VENV="$HOME/.local/share/rea-video/venv"
  "$PY" -m venv "$VENV"
  "$VENV/bin/python" -m pip install -q --upgrade pip
  "$VENV/bin/python" -m pip install -q "$V"
  mkdir -p "$HOME/.local/bin"; ln -sfn "$VENV/bin/rea-video" "$HOME/.local/bin/rea-video"
else
  echo "rea-video CLI skipped: needs Python 3.10-3.14" >&2
fi

# 6. diagram-design: editorial diagrams (HTML/SVG) for explainer visuals. Instructions + local Python checks.
D=$(pin cathrynlavery/diagram-design 1bb5245b95b6c61cc66e616e13005cb8ded7ad36)
copy "$D/skills/diagram-design" "$DEST/diagram-design"

# 7. Herk Edit Kit: its own HyperFrames workspace next to the pipeline (its skills only work
#    inside the kit). Open Claude Code in that folder to use its 406 motion-graphics cards,
#    storytelling and short-form skills. npm ci only; no global installs. setup makes an empty .env.
if [ "${SKIP_HERK:-0}" != "1" ]; then
  K=$(pin nateherkai/herk-edit-kit 10511e5af86fc47756ea89803b397422e2d89284)
  KIT="$(dirname "$REPO")/herk-edit-kit"
  if [ ! -d "$KIT" ]; then
    rsync -a "$K/" "$KIT/"
  fi
  (cd "$KIT" && npm ci --no-audit --no-fund && npm run setup && npm test) || echo "Herk Edit Kit setup reported a problem (see above)" >&2
  echo "Herk Edit Kit workspace: $KIT"
fi

grep -qx "research/" "$REPO/.gitignore" 2>/dev/null || echo "research/" >> "$REPO/.gitignore"

echo "Installed skills in $DEST:"; ls "$DEST"
