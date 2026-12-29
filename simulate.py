"""Evv lifecycle hooks for EvvMyFriend-OrangePiZero2W."""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "product.json").read_text(encoding="utf-8-sig"))
PRODUCT_ID = MANIFEST["id"]
DEFAULT_URL = MANIFEST["evv"]["simulator"]["health_url"]
DEFAULT_PORT = urlsplit(DEFAULT_URL).port
PORT = int(os.getenv("EVV_PANEL_PORT", str(DEFAULT_PORT)))
HEALTH_URL = DEFAULT_URL.replace(f":{DEFAULT_PORT}/", f":{PORT}/", 1)
BASE_URL = f"http://127.0.0.1:{PORT}"
LOG = ROOT / ".evv" / ("sim.log" if PORT == DEFAULT_PORT else f"sim-{PORT}.log")
PID_FILE = ROOT / ".evv" / ("sim.pid" if PORT == DEFAULT_PORT else f"sim-{PORT}.pid")
OPENER = build_opener(ProxyHandler({}))


def is_healthy():
    try:
        with OPENER.open(HEALTH_URL, timeout=2) as response:
            if response.status != 200:
                return False
            if "application/json" in response.headers.get("Content-Type", ""):
                return json.loads(response.read(65536)).get("ok", True) is True
            return True
    except (OSError, ValueError):
        return False


def read_pid():
    try:
        return int(PID_FILE.read_text(encoding="ascii").strip())
    except (OSError, ValueError):
        return None


def run():
    raise SystemExit(subprocess.call([sys.executable, "-u", "-B", "simulation/server.py"], cwd=ROOT))


def start():
    if is_healthy():
        print(BASE_URL)
        return
    if sys.platform != "linux":
        raise SystemExit("Local gpio-sim / CUSE simulation requires Linux or WSL root.")
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("wb") as log:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-B", "simulation/server.py"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    PID_FILE.write_text(f"{proc.pid}\n", encoding="ascii")
    for _ in range(150):
        if is_healthy():
            print(BASE_URL)
            return
        if proc.poll() is not None:
            break
        time.sleep(0.2)
    raise SystemExit(f"Simulator failed to start. See {LOG}")


def status():
    print(json.dumps({
        "product": PRODUCT_ID,
        "url": BASE_URL,
        "health_url": HEALTH_URL,
        "ready": is_healthy(),
        "pid": read_pid(),
    }, ensure_ascii=False))


def logs():
    if not LOG.is_file():
        print("No simulator logs found.")
        return
    print(LOG.read_text(encoding="utf-8", errors="replace")[-3500:])


def test():
    raise SystemExit(subprocess.call([sys.executable, str(ROOT / "tools/evv-sim.py"), "test"], cwd=ROOT))


def stop():
    pid = read_pid()
    if pid is not None and os.name != "nt":
        try:
            os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        for _ in range(80):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
        else:
            try:
                os.killpg(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    PID_FILE.unlink(missing_ok=True)
    print("Stopped")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "start"
    actions = {"start": start, "run": run, "status": status, "test": test, "logs": logs, "stop": stop}
    if cmd not in actions:
        raise SystemExit("Expected start | run | status | test | stop | logs")
    actions[cmd]()
