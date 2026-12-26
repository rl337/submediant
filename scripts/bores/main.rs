mod math;
mod exterior;
use exterior::{ExteriorModel, Point, Panel};
use num_complex::Complex64 as C;
use nalgebra::DMatrix;
use std::f64::consts::PI;

fn main() -> anyhow::Result<()> {
    let r = 0.06;
    let l = 0.1;
    for n in [16,24] {
        let mut panels = Vec::new();
        let mut basis = Vec::new();
        for (x,nx) in [(0.,-1.),(l,1.)] {
            for i in 0..n {
                let a = i as f64 / n as f64;
                let b = (i+1) as f64 / n as f64;
                panels.push(Panel{a:Point{x,r:r*a},b:Point{x,r:r*b},nx,nr:0.,aperture:x==0.});
                if x==0. {
                    let area = b*b-a*a;
                    let q = math::ROOTS[1];
                    let avg = 2.*(b*libm::j1(q*b)-a*libm::j1(q*a))/(q*area*libm::j0(q).abs());
                    basis.push((area,avg));
                }
            }
        }
        for i in 0..3*n/2 {
            let dx = l / (3*n/2) as f64;
            panels.push(Panel{a:Point{x:i as f64*dx,r},b:Point{x:(i+1) as f64*dx,r},nx:0.,nr:1.,aperture:false});
        }
        let chiefs = [0.2,0.4,0.6,0.8].map(|s| Point{x:l*s,r:r*(1.-s)}).to_vec();
        let m = ExteriorModel::new(panels,chiefs,[Point{x:-1.,r:0.},Point{x:-1.,r:1.}],2,r,1.2,344.,2.*PI*2600./344.);
        for f in [1800.,2600.] {
            let z = m.solve(f)?;
            let mut v = DMatrix::zeros(m.panels.len(),1);
            for (i,&(_,avg)) in basis.iter().enumerate() {
                v[(i,0)] = C::new(1.,0.)+C::new(0.25,0.5)*avg;
            }
            let (p,_,res) = m.neumann(f,&v)?;
            let mut held=[C::default();2];
            for (i,&(area,avg)) in basis.iter().enumerate() {
                held[0]+=p[(i,0)]*area;
                held[1]+=p[(i,0)]*area*avg;
            }
            print!("{n},{f},{},{},{res}",z.residual,z.reciprocity_error);
            for x in z.impedance.iter().chain(held.iter()) { print!(",{},{}",x.re,x.im); }
            println!();
        }
    }
    Ok(())
}
