"""Isolate original Balatube voice and record fresh synthetic drives and outputs."""
from hashlib import sha256
from pathlib import Path
from subprocess import check_output, run
import sys
from tempfile import TemporaryDirectory

import numpy as np
from scipy.integrate import solve_ivp

src = Path(sys.argv[1]).read_bytes()
assert sha256(src).hexdigest() == '3649b74991e2682e0f4b191b9f57555d3b7740d8db5877923961bcda52097f91'
code = src.decode().splitlines()
host = '''#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
struct Bank {
'''+'\n'.join(code[29:43]+code[106:171])+'''
};
int main() {
    for (int material : {0, 1}) {
        for (auto row : {material ? Bank::PVC_RATIO : Bank::WOOD_RATIO,
                         material ? Bank::PVC_DECAY : Bank::WOOD_DECAY,
                         material ? Bank::PVC_GAIN : Bank::WOOD_GAIN})
            std::fwrite(row, sizeof(float), 6, stdout);
        for(int n=0; n<4; ++n) {
            Bank::ModalVoice voice;
            float sample;
            for (int i=0; i<3072; ++i) {
                if(std::fread(&sample, sizeof(float), 1, stdin)!=1) return 1;
                float y=voice.process(300, .3f, 24000, material, sample);
                std::fwrite(&y, sizeof(float), 1, stdout);
            }
        }
    }
}
'''
drives = np.zeros((4, 3072), '<f4')
drives[0, 0] = 1
for i, size in enumerate((24, 360, 168), 1):
    noise = np.random.default_rng(321+i).normal(size=size)*np.arange(size, 0, -1)
    drives[i, :size] = noise/np.linalg.norm(noise)
with TemporaryDirectory() as tmp:
    exe = str(Path(tmp)/'voice')
    run(['g++', '-std=c++17', '-O2', '-ffp-contract=off', '-x', 'c++', '-', '-o', exe],
        input=host.encode(), check=True)
    capture = np.frombuffer(check_output([exe], input=drives.tobytes()*2), '<f4').reshape(2, -1)
    metadata = capture[:, :18].reshape(2, 3, 6)
    traces = capture[:, 18:].reshape(2, 4, -1)

def impact(speed):
    def advance(t, state):
        x, y, v, u = state
        force = 80000*(x-y)
        return v, u, -force/.01, force/.04-(600*np.pi)**2*y
    def separate(t, state):
        return state[0]-state[1]
    separate.terminal = True
    separate.direction = -1
    sol = solve_ivp(advance, (0, .008), (0, 0, 1, speed), method='DOP853', dense_output=True,
                    events=separate, rtol=1e-12, atol=1e-14)
    t = sol.t_events[0][0]
    x, y = sol.sol(np.arange(np.ceil(24000*t))/24000)[:2]
    return t, np.pad(80000*(x-y), (0, 192-len(x)))

times, forces = zip(*(impact(v) for v in (-.3, 0., .3)))
np.savez('tests/fixtures/impacts/reference.npz', metadata=metadata, traces=traces, drives=drives,
         times=times, forces=forces)
