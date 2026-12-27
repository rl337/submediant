from acceptance.returns import *
from submediant.bow_motion import ReturningBow, BowContact
from submediant.luthier_acoustic_models import SplitBow, BowProbe
from acceptance.config import AcceptanceConfig
from pyiv import get_injector

services = get_injector(AcceptanceConfig())
for pos in (.1,.2):
    target, slip = grid(pos, 80, 1, False)
    control = services.inject(ReturningBow).trace(BowContact(.4,.8,.8),160,pos,*drive(80))
    print(pos, target[0], max(abs(control.tangential_n-target)), max(abs(control.relative_m_s-slip)))
    for ramp in (80,40):
        print(pos,ramp,[crossing(grid(pos, ramp, r, True)[1], r) for r in (1,2,4)])
        print("immediate", crossing(grid(pos, ramp, 1, False, .4)[1]))
for cc, entry in zip(range(16,129,16), capture()):
    print(cc, duration(entry['stick']), distance(services.inject(SplitBow).render(BowProbe(cc),1000),entry['wave']))
