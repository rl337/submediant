from acceptance.transfers import *
from submediant.pluck_transfer import PluckTransferConfig
from pyiv import get_injector

a = get_injector(PluckTransferConfig()).inject(TransfersActions)
print(a.move_contact(floor=.05),a.load_string(stroke_m=.001),a.move_anjok(positions=[.55,.72]))
clips = np.frombuffer(Path('tests/fixtures/transfers/string.f32').read_bytes(),'<f4').astype(float).reshape(3,-1)
for v, host in zip([.55,.72], clips[1:]):
    lag = np.full(8192,44100/220)
    lag[1024:] = 44100*v/132
    y = a.loop.render(np.maximum(0.,.5-abs(np.arange(8192)/128-.5)),lag,.001,1/3,.999,.9995)
    print(v,loop_errors(y,host,1024),loop_errors(clips[0],host,1024))
for k,t,g,s,*reference in targets()[1]:
    load=a.pick.solve(.001,(.8,.6),k,.64,t,.0008,s)
    flux=a.pole.change(.002,.01,g,load.string_m[0])
    print(k,t,g,s,np.array([load.force_n,*load.string_m,*load.support_m,flux])-reference)
