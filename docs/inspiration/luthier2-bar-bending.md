# Thick bars and held-out plate modes

## Frozen gates on a4ece8c

* **XK11**. Does shear plus rotary inertia improve higher-mode prediction
  over the thin beam? Use free bars, 10 and 25 mm thick, plain and with
  a 40% cosine-squared cut over the middle 60%. Use 12 GPa, 750 kg/m³,
  Poisson ratio 0.3 and shear factor 5/6. Adjust length independently to
  440 Hz for each model. Compare modes 2–4 with a global Legendre
  displacement and rotation calculation. Require its orders 40 and 56
  to agree within 0.2%, native 80 and 160 elements within 1%, fundamental
  within 0.01 Hz and all fine-grid upper frequencies within 1%. Require
  at least 75% RMS relative error reduction per bar versus FreeBarSolver.
  Record individual corrections with shear or rotary inertia suppressed.
* **NF20 and P20a**. On a synthetic 0.30 by 0.22 by 0.002 m plate,
  2700 kg/m³ and Poisson ratio 0.3, excite no audio. Run MAGPIE on
  a 10 mm grid at 200 GPa and 72 GPa. Use translational support
  stiffness 1e16 and rotational stiffness zero, then hold out an
  additional rotational restraint of 1e16. Fit only the first three
  supported frequencies. NF20 requires relative modulus agreement
  with youngcalc and 72 GPa within 0.1% and prediction of modes
  four through six within 0.1%. P20a requires all six restrained
  modes within 0.1% with that same inferred modulus and corresponding
  unit-scale spectrum. Reusing the first support must miss by over
  5% on at least one mode. This tests transfer between prescribed
  supports, not simultaneous recovery of unknown restraints.
* **NF19**. Give VKPlate eigenMAC three rectangular sine modes (1,1),
  (2,1), (1,2) on 8 by 6 and 16 by 12 intervals. Exchange the first
  two on the fine grid, reverse the signs of the original first and
  third. Require the same ordering as the upstream host and the known
  permutation, normalized shape errors below 1e-10 up to sign and
  positive overlap above 0.99 with the interpolated reference after
  native orientation. Unsorted comparison must lose one mode below
  0.1 absolute overlap. Repeated eigenvalues are excluded.
