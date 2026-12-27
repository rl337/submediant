// Compile the four pinned upstream sources from the current working directory.
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {stripTypeScriptTypes} from 'node:module';
import {pathToFileURL} from 'node:url';
for (const [name, file] of Object.entries({types:'types', 'physical/doublereed':'doublereed',
  'physical/dsp':'dsp', 'instruments/oboe_phys':'oboe_phys'})) {
  mkdirSync(name.split('/')[0], {recursive:true});
  writeFileSync(name+'.js', stripTypeScriptTypes(readFileSync(file+'.ts','utf8'), {mode:'transform'}));
}
const {oboeVoice} = await import(pathToFileURL('physical/doublereed.js'));
const {OBOE_PHYS_PREVIEW: oboe} = await import(pathToFileURL('instruments/oboe_phys.js'));
const f0 = 440*2**(-11/12);
for (const psi of [0, 0.5, 2]) {
  const c = {...oboe.params, psi, noise:0};
  const voice = oboeVoice(c, {from:58, p:[0], m:[0], f:[0]});
  const note = {f0, midi:58, h:.5, dur:.2, attackScale:1, articulation:'normal'};
  const io = {sr:48000, slurred:false, rng:()=>.5, f0At:()=>f0, gainAt:()=>1};
  const out = voice(note, io);
  if (!out.every(Number.isFinite)) throw new Error('invalid voice');
  writeFileSync('bell-'+psi+'.raw', new Uint8Array(out.buffer,0,6144*4));
}
