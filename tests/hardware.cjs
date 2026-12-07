'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const product=require('../product.json');
const {loadHardware,readCsv}=require('../sources/gar-my-friend/application/hardware.cjs');
const root=path.resolve(__dirname,'..');

test('Product binds the same application to VM and verified Orange Pi CSV profiles',()=>{
  execFileSync('python', [path.join(root,'tools/simulation-hardware.py')]);
  const vm=loadHardware(path.join(root,product.hardware.simulation));
  const board=loadHardware(path.join(root,product.hardware.physical));
  assert.deepEqual(vm.display,{spi:'/dev/spidev0.0',chip:'/dev/gpiochip0',dc:16,hz:24000000});
  assert.equal(vm.rotary,null);
  const [virtualI2c]=readCsv(path.join(root,product.hardware.simulation,'i2c.csv'));
  const [physicalI2c]=readCsv(path.join(root,product.hardware.physical,'i2c.csv'));
  assert.equal(virtualI2c.dev,'/dev/i2c-10');
  assert.equal(physicalI2c.dev,'/dev/i2c-1');
  assert.equal(virtualI2c.address,physicalI2c.address);
  assert.deepEqual(board.display,{spi:'/dev/spidev1.0',chip:'/dev/gpiochip1',dc:228,hz:16000000,reset:262});
  assert.equal(board.rotary,null,'The owner currently has no KY-040 connected to the physical board');
});
