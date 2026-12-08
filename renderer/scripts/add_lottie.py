"""Add a Lottie JSON animation to the illustrated style's prop library.

    python renderer/scripts/add_lottie.py ~/Downloads/coins.json --name coins-rain \
        --description "gold coins falling into a pile" --source https://lottiefiles.com/... \
        --license "Lottie Simple License"

Download the "Lottie JSON" file from LottieFiles (or anywhere whose license allows
commercial use). The file is copied to renderer/public/lottie/<name>.json and
listed in manifest.json, which the script writer reads to offer it to Claude.
"""
import argparse
import json
import re
import shutil
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "public" / "lottie"
MAX_BYTES = 1_500_000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--name", required=True, help="kebab-case id, e.g. coins-rain")
    ap.add_argument("--description", required=True, help="what it shows, for the script writer")
    ap.add_argument("--source", required=True, help="URL it came from")
    ap.add_argument("--license", required=True)
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.name):
        raise SystemExit("--name must be kebab-case")
    if args.file.stat().st_size > MAX_BYTES:
        raise SystemExit(f"{args.file} is over {MAX_BYTES // 1000} KB; pick a simpler animation")
    data = json.loads(args.file.read_text())
    if not all(k in data for k in ("v", "fr", "ip", "op", "layers")):
        raise SystemExit(f"{args.file} is not Lottie JSON (expected v, fr, ip, op, layers)")
    if any(a.get("p") and not str(a.get("p", "")).startswith("data:") for a in data.get("assets", [])):
        raise SystemExit("animation links external images; export it with images embedded or pick another")

    LIB.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.file, LIB / f"{args.name}.json")
    manifest_path = LIB / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    entry = {
        "name": args.name, "description": args.description, "source": args.source, "license": args.license,
        "seconds": round((data["op"] - data["ip"]) / data["fr"], 2),
    }
    manifest["animations"] = [a for a in manifest["animations"] if a["name"] != args.name] + [entry]
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Added {args.name} ({entry['seconds']}s loop). {len(manifest['animations'])} animations in the library.")


if __name__ == "__main__":
    main()
