"""Build isolated fan455 numerical controls from the pinned external files."""
import hashlib, json, subprocess, sys, tomllib
from pathlib import Path

import numpy as np
from scipy.linalg import eigh

root = Path(sys.argv[1])
def source(name, digest):
    raw = (root/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == digest
    return raw.decode().splitlines()

plate = source('piano_model.rs', '05a9b6b331d9b71ca3818a7b2911a738f37b664193b93cdbc2b6bf80fe3a1b47')
ribs = source('piano_ribs.rs','0bbed583380fc85c8ba939a707fbc1df44e9c05316c530f7e4e1873c42a426fa')
bridges = source('piano_bridges.rs','b1865acee611c92fb9f2964f43fd66b197a4d696d358dad8093b64f434e9d6e4')
params = tomllib.loads('\n'.join(source('piano_params_05.toml','a74a17821b2911a36a6f8850eaa959cad2a22cda3135418cd4c5e8e524c97152')))
tags = params['mesh']
rib = set(map(int,tags['groups_ribs']))
bridge = set(map(int,tags['groups_bridges']))
assert rib-bridge==set(range(25,73)) and bridge-rib==set(range(1,5)) and rib&bridge==set(range(5,25))
assert all('mesh.groups_bridges.get' in stmt for stmt in (ribs[68],bridges[72]))
code = """
#![allow(private_interfaces, non_snake_case, dead_code)]
struct Column([f64;3]);
impl Column {fn sl(&self)->&[f64;3]{&self.0}}
struct Table([Column;3]);
impl Table {fn col(&self,i:usize)->&Column{&self.0[i]}}
struct Basis{f:Table,fx:Table,fy:Table,fz:Table}
struct Jacobian{jac_det:f64}
struct PianoSoundboardMeshBuf<'a>{b0:&'a Basis,b1:&'a Basis,b2:&'a Basis,map:Jacobian}
struct Triangle;
impl Triangle {
    fn quad2(&self,a:&[f64;3],b:&[f64;3],volume:&f64)->f64 {
        a.iter().zip(b).map(|(x,y)|x*y).sum::<f64>()*volume/3.
    }
}
struct PianoSoundboardMesh{iso:[Triangle;1]}
""" + '\n'.join(plate[87:100]+plate[167:263]) + """
fn main(){
    use std::io::{self,BufRead};
    for line in io::stdin().lock().lines(){
        let line=line.unwrap();
        let v: Vec<f64>=line.split_whitespace().map(|x|x.parse().unwrap()).collect();
        let angle=v[0];
""" + plate[143] + """
        let rot = [
""" + '\n'.join(plate[149:151]) + """
        ];
        let mut d=[0.;13];
        for (idx,i,j) in [(10,4,4),(11,5,4),(12,5,5)] {
            d[idx]=(0..2).map(|k|rot[k][i]*v[k+1]*rot[k][j]).sum();
        }
        let model=PlateModel::new(v[3],[0.,0.],d);
        let basis=Basis{
            f:Table(std::array::from_fn(|i|Column(std::array::from_fn(|j|if i==j{2./3.}else{1./6.})))),
            fx:Table(std::array::from_fn(|i|Column([v[5+2*i];3]))),
            fy:Table(std::array::from_fn(|i|Column([v[6+2*i];3]))),
            fz:Table(std::array::from_fn(|_|Column([0.;3]))),
        };
        let mesh=PianoSoundboardMesh{iso:[Triangle]};
        let buf=PianoSoundboardMeshBuf{b0:&basis,b1:&basis,b2:&basis,map:Jacobian{jac_det:v[4]}};
        for i in 0..3 {for j in 0..3 {
            println!("{} {}",model.compute_mass_mat_entry(2,2,i,j,&mesh,&buf).unwrap(),
               model.compute_stiff_mat_entry(2,2,i,j,&mesh,&buf).unwrap());
        }}
    }
}
"""
subprocess.run(['rustc','-O','-','-o',root/'host'],input=code,text=True,check=True)

def collect(deg, add=0., wrong=False):
    lines, maps = [], []
    for j in range(3):
        for i in range(3):
            left = j*4+i
            for tri in [[left,left+1,left+5],[left,left+5,left+4]]:
                xy=np.array([[1., .3*(n%4), .2*(n//4)] for n in tri])
                grad=np.linalg.inv(xy)[1:].T.flatten().tolist()
                group=[0,25,1][i]
                for name,active in [('sb',True),('ribs',group in (bridge if wrong else rib)),('bridges',group in bridge)]:
                    if not active: continue
                    layer=params[name]
                    angle={'sb':params['sb']['angle'],'ribs':np.radians(deg),'bridges':params['bridges']['angle'][0]}[name]
                    shear=np.array(layer['shear_modulus'][1:])*layer['shear_correct']
                    mass=layer['density']+(add if name=='ribs' else 0.)
                    h={'sb':.009,'ribs':.025,'bridges':.04}[name]
                    lines.append(' '.join(map(str,[angle,*shear,mass,.03*h,*grad])))
                    maps.append((tri,i))
    output=subprocess.check_output([root/'host'],input='\n'.join(lines),text=True)
    matrices=np.fromstring(output,sep=' ').reshape(len(maps),3,3,2)
    full=np.zeros((16,16,2))
    totals=np.zeros(3)
    for (tri,i),block in zip(maps,matrices):
        full[np.ix_(tri,tri)]+=block
        totals[i]+=block[:,:,0].sum()
    m,k=full[np.ix_([5,6,9,10],[5,6,9,10])].T
    values,vectors=eigh(k,m)
    s=2j*np.pi*np.array([120.,480.,1050.])[:,None]
    result=np.array([(vectors*factor)@vectors.T for factor in s/(values+16*s+s*s)])
    return totals,result

m,a=collect(0)
n,b=collect(60)
assert np.array_equal(m,n)
delta=collect(0,100)[0]-m
adverse=collect(0,100,True)[0]-collect(0,0,True)[0]
assert np.max(abs(delta-[0,.45,0]))<1e-12 and abs(adverse[2]-.45)<1e-12
print(json.dumps(dict(correct=delta.tolist(),rejected=adverse.tolist(),
                      fields=np.stack([a.real,a.imag,b.real,b.imag]).tolist()),allow_nan=False))
