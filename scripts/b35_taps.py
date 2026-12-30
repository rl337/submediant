"""Instrument a scratch copy of Resonant Grand, leaving the pinned tree intact."""
from pathlib import Path
from hashlib import sha256
from subprocess import run,check_output
root=Path('build/luthier2')
out=root/'batch35'
grand=root/'REF15/ResonantGand'
src=grand/'src'
table=root/'REF15/num2'
pin='1f0ba8f7daed7e1bf708101642479e5c3047859d'
for path in [*src.glob('*.hpp'),*src.glob('*.cpp'),*grand.glob('include/grand/*.hpp')]:
    assert path.read_bytes()==check_output(['git','-C',grand,'show',pin+':'+str(path.relative_to(grand))])
assert sha256((table/'instrument.inc').read_bytes()).hexdigest()=='33ad70bf067d07240dc4f6c95b2ce9f4e33397b9d9668610b1151c35d99641cb'
code=(src/'piano.cpp').read_text()
def edit(before,after):
    global code
    assert code.count(before)==1, before
    code=code.replace(before,after)
edit('    Stereo step() noexcept {','''    Stereo step() noexcept {
        float probe[11]={};
        const auto pin=probeKey-17;
        float prior[3]={};''')
edit('board.apply(k.front,frontKick[i]);','''board.apply(k.front,frontKick[i]);
            int j0=k.front.first-maxPins;
            probe[2+j0]+=k.front.a*frontKick[i];
            probe[3+j0]+=k.front.b*frontKick[i];''')
edit('board.impulse[k.front.first+1]+=k.front.b*j;\n            }\n            if (k.action', '''board.impulse[k.front.first+1]+=k.front.b*j;
                probe[5+j0]+=k.front.a*j;
                probe[6+j0]+=k.front.b*j;
            }
            if (k.action''')
edit('k.action*=noiseRate;', '''k.action*=noiseRate;
                probe[5+j0]+=k.front.a*j;
                probe[6+j0]+=k.front.b*j;''')
edit('        board.prepare();','''        probe[0]=board.impulse[pin];
        for(int n=0;n<3;++n)prior[n]=board.impulse[maxPins+n];
        board.prepare();
        for(int n=0;n<3;++n){
            probe[8+n]=board.impulse[maxPins+n];
            probe[5+n]+=probe[8+n]-prior[n];
        }''')
edit('s=board.microphone(s);','''probe[1]=board.velocity[pin];
        std::fwrite(probe,sizeof(float),11,stderr);
        s=board.microphone(s);''')
(out/'probe.cpp').write_text('#include <cstdio>\n#include <cstdlib>\nint probeKey;\n'+code+'''
int main(int argc,char** argv){
    grand::Settings settings;
    settings.room=0; settings.stretch=0;
    grand::Piano piano(settings);
    probeKey=std::atoi(argv[1]);
    piano.noteOn(probeKey,std::atoi(argv[2]));
    float left[48000],right[48000];
    piano.render(left,right,48000);
    std::fwrite(left,sizeof(float),48000,stdout);
}
''')
run(['g++','-std=c++20','-O2','-pthread','-I'+str(src),'-I'+str(table),'-I'+str(grand/'include'),
     out/'probe.cpp',src/'board.cpp',src/'flight.cpp','-o',out/'probe'],check=True)
rows=(root/'batch34/ports').read_text().splitlines()+(out/'new').read_text().splitlines()
assert len(rows)==14
for row in rows:
    k,v,h=row.split()[:3]
    result=run([out/'probe',k,v],capture_output=True,check=True)
    assert sha256(result.stdout).hexdigest()==h,(k,v)
    assert len(result.stderr)==48000*11*4,len(result.stderr)
    (out/f'{k}-{v}.raw').write_bytes(result.stderr)
    print(k,v,sha256(result.stderr).hexdigest(),flush=True)
