"""VM integration: the panel is replaceable and never decides an expression."""
import base64
import hashlib
import json
from pathlib import Path
import socket
import stat
import subprocess
import time
import urllib.request

def get(url):
    with urllib.request.urlopen(url,timeout=4) as response:return json.load(response)
def set_expression(emotion):
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(4)
        peer.connect(str(Path('.gar/friend.sock').resolve()))
        payload={'type':'tool','name':'change_emotion','args':{'emotion':emotion}}
        peer.sendall((json.dumps(payload)+'\n').encode())
        with peer.makefile() as stream:
            response=json.loads(stream.readline())
    assert response['ok'], response
def pixels():
    value=get('http://127.0.0.1:8080/api/state')['spi']['gc9a01']['pixels']
    return hashlib.sha256(base64.b64decode(value)).hexdigest()
def service(*args):
    return subprocess.check_output(['sudo','systemctl',*args],text=True).strip()
def changed(previous):
    for _ in range(40):
        if pixels()!=previous:return
        time.sleep(.1)
    raise AssertionError('Application did not produce a new SPI frame')

for name in ['spidev0.0','gpiochip0','i2c-10']:
    assert stat.S_ISCHR(Path('/dev',name).stat().st_mode)
assert not Path('/dev/i2c-1').exists(),'Unused actuator device is still running'
pid=int(service('show','garmyfriend','-p','MainPID','--value'))
assert pid>1 and b'scripts/run-face.cjs' in Path(f'/proc/{pid}/cmdline').read_bytes()
assert not get('http://127.0.0.1:8080/api/state')['hardware']['gpio'].get('rotary')

# Stop the panel entirely: the application still handles commands and writes SPI.
service('stop','garmyfriend-panel')
try:
    assert service('is-active','garmyfriend')=='active'
    assert int(service('show','garmyfriend','-p','MainPID','--value'))==pid
    set_expression('neutral')
    time.sleep(.6)
    before=pixels()
    set_expression('happy')
    changed(before)
finally:
    service('start','garmyfriend-panel')
for _ in range(40):
    try:
        if get('http://127.0.0.1:8773/health')['ok']:break
    except OSError:pass
    time.sleep(.2)
assert get('http://127.0.0.1:8773/health')['ok']
print('PASS: virtual SPI/GPIO/I2C; application controls the display with the panel stopped')
