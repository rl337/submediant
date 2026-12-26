from acceptance.history import endpoints, sustained, splice, StringSessions
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
import numpy as np
sessions=get_injector(AcceptanceConfig()).inject(StringSessions)
for domain in ('tuning','loss','exciter','structure','noise'):
 *_,a,b=endpoints(sessions,domain)
 for start in (720,721,911):
  for driven,(x,y) in enumerate(((a,b),(sustained(a),sustained(b)))):
   step=np.diff(np.sin(np.arange(481)*np.pi/960)**2)
   print(domain,start,driven,splice(x,y,start),np.max(abs(step*(x-y)[start+1:start+481])))
