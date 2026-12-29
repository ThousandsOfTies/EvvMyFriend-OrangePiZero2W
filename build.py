"""Evv build hook for EvvMyFriend-OrangePiZero2W."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET_BUILD = "scripts/product-target-build.sh"


def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"))


def write_if_changed(relative, content):
    path = ROOT / relative
    encoded = content.encode("utf-8")
    if not path.exists() or path.read_bytes() != encoded:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded)


def validate():
    return subprocess.run([sys.executable, str(ROOT / "tools/product.py"), "validate"], cwd=ROOT, check=False).returncode


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "build"
    if action not in ("build", "prepare", "simulation", "validate"):
        raise SystemExit("Expected build, prepare, simulation or validate")
    code = validate()
    if code != 0:
        raise SystemExit(code)
    if action == "validate":
        return
    manifest = read_json("product.json")
    if action == "prepare":
        meta = {
            "id": manifest["id"],
            "board_profile": manifest.get("board_profile"),
            "build_profiles": manifest["evv"]["build_profiles"],
            "build_runtime": manifest["evv"]["build_runtime"],
        }
        write_if_changed(".evv/product-meta.json", json.dumps(meta, indent=2) + "\n")
        return
    if action == "simulation":
        raise SystemExit(subprocess.call([sys.executable, str(ROOT / "tools/evv-sim.py"), "build"], cwd=ROOT))
    if sys.platform != "linux":
        raise SystemExit(f"Target build ({TARGET_BUILD}) requires Linux or WSL.")
    raise SystemExit(subprocess.call(["bash", str(ROOT / TARGET_BUILD)], cwd=ROOT))


if __name__ == "__main__":
    main()
