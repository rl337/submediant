import {readFileSync,writeFileSync} from 'node:fs'
import {Engine} from './g/src/audio/engine.mjs'
import {scale,blows} from './g/src/audio/scale.mjs'
import {HIT,settings} from './g/src/audio/sequence.mjs'
import {voicing} from './g/src/audio/voicing.mjs'
import {woundModes} from './g/src/audio/winding.mjs'
import model from './g/src/audio/model.json' with {type:'json'}
const wasm=new WebAssembly.Module(readFileSync('g/src/audio/physical.wasm'))
for(const m of [29,33,37])for(const [front,back] of [[.016,.010],[.024,.014]]){
 const strings=scale.map(p=>p.midi===m?{...p,jacket:{...p.jacket,front,back}}:p)
 const p=strings[m-21], {B,hz}=voicing(p,model)
 const engine=new Engine(wasm,strings,48000)
 engine.apply({...settings,hall:0,voice:0,mix:0,gain:.2,mechanical:0})
 engine.clear()
 engine.send([[0,HIT,m,blows[80]]])
 const l=new Float32Array(48000),r=new Float32Array(48000)
 engine.render(l,r)
 const interleaved=new Float32Array(96000)
 for(let i=0;i<48000;i++){interleaved[2*i]=l[i];interleaved[2*i+1]=r[i]}
 const name='g'+m+'-'+(1000*front)
 writeFileSync(name+'.f32',interleaved)
 console.log(JSON.stringify([name,m,hz,B,p.length,front,back,p.jacket.ratio,p.jacket.stiffness,woundModes(p,B).slice(0,24).map(x=>x.ratio)]))
}
