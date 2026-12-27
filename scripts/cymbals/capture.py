"""Build standalone Los Platos engine with two observation taps."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

source = Path(sys.argv[1]).read_bytes()
assert sha256(source).hexdigest() == '4cb26f4747e4da59fde5694f0459630915a2d89ce3f05073a5966064833407fa'
cpp = source.decode().split('// SIMPLE REVERB')[0].replace(
    '#include <distingnt/api.h>', '#include <cstdint>\n#include <cstdio>\nfloat ping, residue;')
cpp = cpp.replace('float output = modal + transient + washNoise;',
                  'ping = modal; residue = washNoise; float output = modal + transient + washNoise;')
cpp += """
int main(){
    for (float grip : {0.f,.2f,.5f,.9f,.76f}){
        CymbalEngine engine;
        engine.setSampleRate(48000);
        engine.configure(1,0,1,0,50,50);
        engine.trigger(.2f);
        for(int i=0;i<256;++i){
            engine.updateChoke((i>=128 && i<160) ? grip : 0.f);
            engine.process();
            std::printf("%.9g %.9g\\n",ping,residue);
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    host = Path(tmp)/'crash'
    subprocess.run(['g++', '-include', 'initializer_list', '-x', 'c++', '-std=c++17', '-O2', '-o', host, '-'],
                   input=cpp.encode(), check=True)
    traces = np.loadtxt(subprocess.check_output([host]).splitlines()).reshape(5, 256, 2)
assert np.isfinite(traces).all() and (traces[:, :128] == traces[0, :128]).all()
assert np.array_equal(traces[0], traces[1])
traces.astype('<f4').tofile('tests/fixtures/cymbals/strike.f32')
