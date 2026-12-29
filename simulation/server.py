"""Local simulator server wrapper for EvvMyFriend-OrangePiZero2W."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    if sys.platform != "linux":
        raise SystemExit("Local gpio-sim / CUSE simulation requires Linux or WSL root.")
    raise SystemExit(subprocess.call([sys.executable, "-u", str(ROOT / "tools/evv-sim.py"), "run"], cwd=ROOT))


if __name__ == "__main__":
    main()
