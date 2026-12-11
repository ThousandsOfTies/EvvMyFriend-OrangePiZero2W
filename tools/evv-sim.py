"""Run the Orange Pi Product's actual deployment payload on ARM64 WSL."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import Request, urlopen

from embedded_workbench.linux_sim import build_devices, local_devices
from embedded_workbench.simulation import endpoint, healthy, until

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
TOOLS = ROOT / PRODUCT["components"]["tools"]
RUNTIME = TOOLS / "targets/linux-device/runtime"
HARDWARE = ROOT / PRODUCT["hardware"]["simulation"]
OUTPUT = ROOT / "artifacts/evv/simulation"
BUNDLE = ROOT / "artifacts/from-codespace/files/app"
BINARIES = BUNDLE / PRODUCT["build"]["directory"]
HEALTH = PRODUCT["evv"]["simulator"]["health_url"]
PANEL = HEALTH.removesuffix("/health")


def call(path, data=None):
    request = PANEL + path
    if data is not None:
        request = Request(request, json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=3) as response:
        return response.read()


def test_frame():
    frame = call("/api/io/frame")
    if len(frame) != 240 * 240 * 2 or len(set(zip(frame[::2], frame[1::2]))) <= 1:
        raise ValueError("Expected a rendered 240 x 240 RGB565 frame")
    print("Display SHA-256:", hashlib.sha256(frame).hexdigest())

def receipt():
    hashes = {}
    for name in PRODUCT["build"]["outputs"]:
        with (BINARIES / name).open("rb") as source:
            hashes[name] = hashlib.file_digest(source, "sha256").hexdigest()
    return hashes


def verify():
    if not BINARIES.is_dir():
        raise ValueError("Run evv product build to create the ARM64 target package first")
    hashes = receipt()
    if hashes != json.loads((OUTPUT / "target-sha256.json").read_text(encoding="utf-8")):
        raise ValueError("Target binaries have changed. Run evv product build --for simulation again.")
    return hashes


def build():
    if not BINARIES.is_dir():
        raise ValueError("Run evv product build to create the ARM64 target package first")
    subprocess.run([sys.executable, str(ROOT / "tools/simulation-hardware.py")], check=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    build_devices(RUNTIME, OUTPUT, HARDWARE)
    (OUTPUT / "target-sha256.json").write_text(json.dumps(receipt(), indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)


def run():
    hashes = verify()
    with local_devices(runtime=RUNTIME, hardware=HARDWARE, binaries=OUTPUT, port=8080) as sim:
        sim.start_bridge()
        sim.start_stubs()
        effects = sim.directory / "effects"
        socket = sim.directory / "friend.sock"
        env = {
            "GAR_SIM_ENVIRONMENT": "evv-wsl",
            "GAR_SIM_HARDWARE_DIR": str(sim.hardware),
            "GAR_SIM_EFFECTS_DIR": str(effects),
            "GAR_SIM_CONTROL_SOCKET": str(socket),
            "GAR_BIN_DIR": str(BINARIES),
            "GAR_BUILD_ID": hashes["device-output"],
            "GAR_FRIEND_LIVE": "0",
            "GAR_LIVE_BROKER_CONFIG": "",
            "ROBOT_PANEL_ORIGIN": "",
        }
        subprocess.run(["node", str(ROOT / "simulation/prepare-effects.cjs")], env={**sim.env, **env}, check=True)
        sim.launch(["node", str(BUNDLE / PRODUCT["launch"]["entrypoint"])],
                   env={**env, "GAR_EFFECTS_DIR": str(effects), "GAR_FRIEND_CONTROL_SOCKET": str(socket)})
        sim.launch(["node", str(ROOT / "simulation/server.cjs"), "--port", str(endpoint(HEALTH).port)], env=env)
        until(lambda: healthy(HEALTH), children=sim.children)
        sim.wait()


def test():
    hashes = verify()
    test_frame()
    health = json.loads(call("/health"))
    if health["appBuildId"] != hashes["device-output"]:
        raise ValueError("The running App is not using the tested target build")
    call("/api/body", {"mode": "lie", "from": "stand"})
    try:
        until(lambda: any(not item["fullOff"] for item in
                          json.loads(call("/api/state"))["pwm"]["controller"]["channels"]))
    finally:
        call("/api/body", {"mode": "stop"})
    until(lambda: all(item["fullOff"] for item in
                      json.loads(call("/api/state"))["pwm"]["controller"]["channels"]))
    print("PASS: the target binaries rendered SPI pixels and drove virtual PWM; all outputs are off")
    print(hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "run", "test"))
    try:
        {"build": build, "run": run, "test": test}[parser.parse_args().action]()
    except KeyboardInterrupt:
        pass
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"MyFriend simulator: {error}")
