"""Generate this Product's simulator I/O bindings from its canonical CSVs."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
product = json.loads((root / "product.json").read_text(encoding="utf-8"))
sys.path.insert(0, str(root / product["components"]["tools"] / "composition"))
from hardware_profiles import generate
from product import inside


def main():
    hardware = product["hardware"]
    generate(
        inside(root, hardware["physical"]),
        inside(root, hardware["simulation_overrides"]),
        inside(root, hardware["simulation"], exists=False),
        tables=("gpio", "spi", "i2c"),
    )


if __name__ == "__main__":
    main()
