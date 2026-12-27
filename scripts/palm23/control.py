"""Independent exact modal controls and isolated Tao capture. Run from root."""
from math import cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

import numpy as np


def palm(angle, major, minor):
    # Equal modal frequency lets us solve separately in the palm's principal axes.
    omega = tau*200
    c, s = cos(angle), sin(angle)
    rotation = np.array([[c,-s],[s,c]])
    q, v = [], []
    for radius, initial in zip((major, minor), (c+s, c-s), strict=True):
        loss = 3+500*(radius/.2)**2
        w = sqrt(omega**2-loss**2)
        t = .05
        q.append(initial*exp(-loss*t)*sin(w*t)/w)
        v.append(initial*exp(-loss*t)*(cos(w*t)-loss*sin(w*t)/w))
    return .5*((omega*(rotation@q))**2+(rotation@v)**2)


def gesture(n):
    t = np.arange(1024)/24000
    impulse = np.zeros(len(t))
    for frequency in (200, 3600):
        w = sqrt((tau*frequency)**2-400)
        impulse += np.exp(-20*t)*(np.cos(w*t)-20/w*np.sin(w*t))
    pulse = np.sin(np.pi*(np.arange(n)+.5)/n)**2
    dry = np.convolve(pulse/pulse.sum(), impulse)[:1024]
    return np.stack((dry, np.convolve(dry, [.5,.5])[:1024]))


lines = Path(sys.argv[1]).read_text().splitlines()
probes = np.loadtxt(lines[:17])
traces = np.loadtxt(lines[17:]).astype('<f4').reshape(3,128,6,7)
energy = np.array([palm(a,b,c) for a in (0,pi/4,pi/2)
                   for b,c in ((.04,.01),(.02,.02))]).reshape(3,2,2)
outputs = np.stack([gesture(n) for n in (6,48)])
print(energy)
print('Force contrast',np.linalg.norm(outputs[1,0]-outputs[0,0])/np.linalg.norm(outputs[0,0]))
print('Filter contrast',np.linalg.norm(outputs[0,1]-outputs[0,0])/np.linalg.norm(outputs[0,0]))
np.savez_compressed('tests/fixtures/palms/reference.npz', probes=probes, traces=traces,
                    energy=energy, outputs=outputs)
