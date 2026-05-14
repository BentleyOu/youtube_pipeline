#!/bin/bash
cd "$(dirname "$0")"
source .venv/bin/activate
python scripts/run_pipeline_upload.py topics/episodes/401k_vs_roth_2026.json --privacy private
echo ""
echo "✅ Done! Check output/runs/ for your video and publish.json for the YouTube URL."
read -p "Press Enter to close..."
