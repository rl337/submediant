from acceptance.history import *
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
sessions=get_injector(AcceptanceConfig()).inject(StringSessions)
for domain in ('tuning','loss','exciter','structure','noise'):
 *_,a,b=endpoints(sessions,domain)
 print(domain,splice(a,b,720),splice(sustained(a),sustained(b),720))
