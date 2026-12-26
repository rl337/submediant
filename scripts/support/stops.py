from acceptance.support import expected_stops, expected_pressure
import numpy as np
from itertools import product
for travel,mass in ((.01,.05),(.02,.25)):
    for press,release in product((.2,.4,.8),repeat=2):
        times,switches,loads=expected_stops(travel,mass,press,release)
        trace=expected_pressure(times[-1]+np.arange(960)/48000,times,loads)
        print(travel,press,release,*times,*switches,*loads,np.max(np.abs(trace)))
