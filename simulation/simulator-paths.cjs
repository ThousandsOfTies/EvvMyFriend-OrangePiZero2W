'use strict';
const fs = require('node:fs');
const path = require('node:path');

function simulatorPaths(root, environment) {
  if (process.platform !== 'linux') throw new Error('A Linux simulator is required');
  if (environment === 'virtualbox-linux' && process.arch === 'x64') {
    return {hardware: path.join(root, require(path.join(root, 'product.json')).hardware.simulation),
            effects: path.join(root, '.gar/body-sim'), socket: path.join(root, '.gar/friend.sock')};
  }
  if (environment === 'evv-wsl' && process.arch === 'arm64') {
    const {GAR_SIM_HARDWARE_DIR: hardware, GAR_SIM_EFFECTS_DIR: effects, GAR_SIM_CONTROL_SOCKET: socket} = process.env;
    if (hardware && effects && socket && [hardware, effects, socket].every(path.isAbsolute)) {
      return {hardware, effects, socket};
    }
  }
  throw new Error('Body controls require the dedicated Linux simulator');
}

function requireVirtualI2C(device) {
  const stat = fs.statSync(device, {bigint: true});
  if (!stat.isCharacterDevice()) throw new Error('Expected a CUSE character device');
  const dev = stat.rdev;
  const major = ((dev >> 8n) & 0xfffn) | ((dev >> 32n) & ~0xfffn);
  const minor = (dev & 0xffn) | ((dev >> 12n) & ~0xffn);
  const driver = fs.realpathSync(`/sys/dev/char/${major}:${minor}`);
  if (path.dirname(driver) !== '/sys/devices/virtual/cuse') {
    throw new Error('Physical I2C is unavailable to the simulator');
  }
}

module.exports = {simulatorPaths, requireVirtualI2C};
