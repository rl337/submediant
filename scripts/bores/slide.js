const horn = require(process.argv[2]);
for (const n of [512, 1024]) {
  for (const slope of [0, 2, 1.25]) {
    const profile = x => slope;
    const roots = horn.findModes(profile, { maxModes: 3, steps: n, scanStep: .12 });
    for (const k of [.5, 1]) {
      const integral = horn.integrate(profile, k, 1, n).reduce((sum, {x, p}, i) =>
        sum + (i === 0 || i === n ? 1 : i % 2 ? 4 : 2) * Math.exp(-slope*x)/(p*p), 0)/(3*n);
      for (const radius of [.006,.012]) {
        const reactance = k*344*1.2*integral/(Math.PI*radius**2);
        console.log([n,slope,k,radius,...roots,reactance].join(','));
      }
    }
  }
}
