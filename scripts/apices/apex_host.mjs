// Run beside oboe.mjs in an isolated upstream checkout.
import {readFileSync, writeFileSync} from 'node:fs';
import {Wander} from './trumpet/dsp.mjs';
const original = readFileSync(new URL('oboe.mjs', import.meta.url), 'utf8');
const site = 'dpPrev = gamma - p;';
if (original.split(site).length !== 2) throw Error('pressure tap changed');
writeFileSync(new URL('tapped.mjs', import.meta.url),
              original.replace(site, site + ' globalThis.samples.push(p);'));
Wander.prototype.tick = () => 0;
const {render, tune} = await import('./tapped.mjs');
tune.correct = false;
for (const length of [80, 60]) {
    tune.over = {x0: length/1000};
    globalThis.samples = [];
    render({midi: 69, velocity: .75, duration: .2, vibrato: 0, breath: 0});
    const p = Float64Array.from(globalThis.samples.slice(0, 15360));
    writeFileSync(length+'.raw', Buffer.from(p.buffer));
}
