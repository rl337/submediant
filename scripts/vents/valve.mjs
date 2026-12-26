import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
const {PistonBore}=await import(pathToFileURL(resolve(process.argv[2], 'chimera/src/dsp/bore.js')))
const result=[]
for (const reopen of [864,981]) {
  const bore=new PistonBore(48000,343.4,[false,false,true])
  const rows=[]
  for(let n=0;n<2048;n++){
    if(n===0||n===reopen) bore.setValves([false,false,n===reopen])
    const pulse=n>=375&&n<425? Math.sin((n-375)*Math.PI/50):0
    bore.segments[0].forward[bore.segments[0].n-1]=pulse
    bore.segments[1].backward[0]=-0.3*pulse
    bore.step(0,0)
    rows.push([bore.right[0],bore.left[1]])
  }
  result.push(rows)
}
console.log(JSON.stringify(result))
