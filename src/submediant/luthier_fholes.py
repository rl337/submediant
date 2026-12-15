"""Offline f-hole airflow and MITC4 plate diagnostics, independent of audio fitting."""
from dataclasses import dataclass, asdict
import numpy as np
from scipy import linalg, sparse, special
from scipy.sparse import linalg as spla
from scipy.spatial.distance import cdist
from scipy.ndimage import label
from .component_model import require, number, identity
from .luthier_geometry_body import PlateGeometry


@dataclass(frozen=True)
class FHoleShape:
    """Authored pair of S-shaped apertures, with every length expressed in metres.

    length_m and slot_width_m define each slot; sweep_m controls its centerline,
    eye_radius_m the terminal eyes, and separation_m the pair spacing. Overlapping
    pairs are rejected. ``area_reference`` integrates the contour independently of
    the mechanical mesh. Equal-area circle/ellipse controls require explicit area.

    Examples:
        >>> shape = FHoleShape()
        >>> shape.length_m, shape.separation_m
        (0.07, 0.064)"""
    length_m: float = .070
    slot_width_m: float = .0035
    sweep_m: float = .007
    eye_radius_m: float = .0045
    separation_m: float = .064

    def __post_init__(self):
        for name, lo, hi in (('length_m', .03, .20), ('slot_width_m', .002, .018),
                            ('sweep_m', 0, .03), ('eye_radius_m', .003, .018),
                            ('separation_m', .035, .18)):
            number(getattr(self, name), lo, hi, name)
        require(self.separation_m > 2*(self.sweep_m+self.eye_radius_m), 'Overlapping hole pair')

    def contains(self, x, y, kind='f', area=None, single=False):
        """Coordinates centered on the plate. Authored S-slot with terminal eyes."""
        require(kind in ('f', 'circle', 'ellipse', 'uncut'), 'Unknown contour')
        x, y = np.broadcast_arrays(x, y); result = np.zeros(x.shape, dtype=bool)
        if kind == 'uncut': return result
        if kind != 'f': require(area is not None and np.isfinite(area) and area > 0, 'Positive total reference area required')
        for side in ((1,) if single else (-1, 1)):
            local_y = side*y-self.separation_m/2
            if kind == 'circle':
                radius = np.sqrt(area/(2*np.pi)); result |= x*x+local_y*local_y <= radius*radius
            elif kind == 'ellipse':
                a = self.length_m/2; b = area/(2*np.pi*a)
                result |= (x/a)**2+(local_y/b)**2 <= 1
            else:
                # Piecewise-linear centerline, fixed independently of numerical mesh.
                t = np.linspace(-1, 1, 65)
                line = np.column_stack((self.length_m*t/2, self.sweep_m*np.sin(np.pi*t/2)))
                inside = np.zeros(x.shape, dtype=bool)
                for start, end in zip(line[:-1], line[1:]):
                    delta = end-start
                    u = np.clip(((x-start[0])*delta[0]+(local_y-start[1])*delta[1])/np.dot(delta, delta), 0, 1)
                    inside |= (x-start[0]-u*delta[0])**2+(local_y-start[1]-u*delta[1])**2 <= (self.slot_width_m/2)**2
                for center in (line[0], line[-1]):
                    inside |= (x-center[0])**2+(local_y-center[1])**2 <= self.eye_radius_m**2
                result |= inside
        return result

    def area_reference(self):
        spacing = .0002
        # Retain the historical integration grid exactly for violin-sized holes.
        ex = max(.055, np.ceil((self.length_m/2+self.eye_radius_m+spacing)/spacing)*spacing)
        ey = max(.06, np.ceil((self.separation_m/2+self.sweep_m+self.eye_radius_m+spacing)/spacing)*spacing)
        x = np.arange(-ex+spacing/2, ex, spacing)
        y = np.arange(-ey+spacing/2, ey, spacing)
        return float(self.contains(x[:, None], y[None, :]).sum()*spacing**2)


@dataclass(frozen=True)
class ApertureSolveOptions:
    maximum_cells: int = 4000
    wall_m: float = .0028
    def __post_init__(self):
        require(type(self.maximum_cells) is int and 100 <= self.maximum_cells <= 6000, 'Bounded aperture mesh required')
        number(self.wall_m, 0, .008, 'Aperture wall')


class ApertureSolver:
    def __init__(self, options: ApertureSolveOptions): self.options = options

    def solve(self, points, spacing):
        points = np.asarray(points, dtype=float)
        require(points.ndim == 2 and points.shape[1] == 2 and 4 <= len(points) <= self.options.maximum_cells
                and np.isfinite(points).all(), 'Invalid or oversized aperture mesh')
        number(spacing, .0001, .01, 'Aperture cell spacing')
        distances = cdist(points, points)
        np.fill_diagonal(distances, np.inf)
        require(np.min(distances) >= spacing*.999, 'Overlapping or duplicate aperture cells')
        kernel = spacing**2/(2*np.pi*distances)
        # Exact integral over the self square: integral(1/r)dA = 4*h*asinh(1).
        np.fill_diagonal(kernel, 4*spacing*np.arcsinh(1)/(2*np.pi))
        flux = linalg.solve(kernel, np.ones(len(points)), assume_a='pos')
        require(np.isfinite(flux).all() and np.min(flux) > 0, 'Invalid aperture flux; no clipping allowed')
        residual = float(np.max(abs(kernel@flux-1)))
        area = len(points)*spacing**2
        conductivity = float(.5*spacing**2*flux.sum())
        finite = 1/(1/conductivity+self.options.wall_m/area)
        return dict(cells=len(points), spacingM=spacing, areaM2=area,
            thinConductivityM=conductivity, finiteWallConductivityM=finite,
            minimumFlux=float(flux.min()), relativeResidual=residual,
            convention='potential1 on aperture, kernel1/(2pi r); two-sided conductivity=0.5 integral(flux)',
            finiteWall='Series inverse conductivity t/A, approximate; not a thick-wall BEM solve'), flux

    def contour(self, shape, kind, spacing, area=None, single=False):
        extent_x = shape.length_m/2+shape.eye_radius_m+spacing
        extent_y = shape.separation_m/2+shape.sweep_m+max(shape.eye_radius_m, np.sqrt((area or 0)/(2*np.pi)))+spacing
        nx = int(np.ceil(extent_x/spacing)); ny = int(np.ceil(extent_y/spacing))
        x = (np.arange(-nx, nx)+.5)*spacing; y = (np.arange(-ny, ny)+.5)*spacing
        xx, yy = np.meshgrid(x, y, indexing='ij')
        mask = shape.contains(xx, yy, kind, area, single)
        components = label(mask)[1]
        require(components == (1 if single else 2), 'Aperture mesh lost opening connectivity')
        points = np.column_stack((xx[mask], yy[mask]))
        report, flux = self.solve(points, spacing); report['openingComponents'] = components
        return report, points, flux


@dataclass(frozen=True)
class CutPlateOptions:
    length_m: float = .20
    width_m: float = .12
    thickness_m: float = .0028
    density_kg_m3: float = 440.
    ex_pa: float = 11e9
    ey_pa: float = .8e9
    gxy_pa: float = .65e9
    gxz_pa: float = .65e9
    gyz_pa: float = .08e9
    poisson_xy: float = .3
    foot_spacing_m: float = .032
    bridge_height_m: float = .032
    patch_length_m: float = .008
    patch_width_m: float = .005
    damping_ratio: float = .04

    def __post_init__(self):
        for name, lo, hi in (
            ('length_m', .1, .85), ('width_m', .08, .5), ('thickness_m', .0002, .008),
            ('density_kg_m3', 250, 900), ('ex_pa', 1e9, 25e9), ('ey_pa', .05e9, 25e9),
            ('gxy_pa', .02e9, 12e9), ('gxz_pa', .02e9, 12e9), ('gyz_pa', .02e9, 12e9),
            ('poisson_xy', .05, .49), ('foot_spacing_m', .02, .10), ('bridge_height_m', .02, .10),
            ('patch_length_m', .004, .035), ('patch_width_m', .003, .025), ('damping_ratio', .01, .15),
        ): number(getattr(self, name), lo, hi, name)
        require(1-self.poisson_xy**2*self.ey_pa/self.ex_pa > 0, 'Invalid reciprocal material stiffness')
        require(self.foot_spacing_m+self.patch_width_m < self.width_m and self.patch_length_m < self.length_m, 'Bridge patches must lie inside the plate')

    def payload(self): return dict(format='submediant.cut-plate-diagnostic', version=1, **asdict(self))


def shape_functions(xi, eta, hx, hy):
    sx = np.array([-1, 1, 1, -1]); sy = np.array([-1, -1, 1, 1])
    n = (1+sx*xi)*(1+sy*eta)/4
    dx = sx*(1+sy*eta)/(2*hx); dy = sy*(1+sx*xi)/(2*hy)
    return n, dx, dy


def shear(xi, eta, hx, hy):
    n, dx, dy = shape_functions(xi, eta, hx, hy)
    b = np.zeros((2, 12)); b[0, 0::3] = dx; b[0, 1::3] = -n
    b[1, 0::3] = dy; b[1, 2::3] = -n
    return b


def element_matrices(options, hx, hy):
    """Rectangular MITC4, rotations are slope DOFs, gamma=grad(w)-theta."""
    o = options; h = o.thickness_m; den = 1-o.poisson_xy**2*o.ey_pa/o.ex_pa
    d = h**3/12*np.array([[o.ex_pa/den, o.poisson_xy*o.ey_pa/den, 0],
                          [o.poisson_xy*o.ey_pa/den, o.ey_pa/den, 0], [0, 0, o.gxy_pa]])
    ds = (5/6)*h*np.diag([o.gxz_pa, o.gyz_pa])
    k = np.zeros((12, 12)); mass = k.copy()
    ties = [shear(0, -1, hx, hy)[0], shear(0, 1, hx, hy)[0],
            shear(-1, 0, hx, hy)[1], shear(1, 0, hx, hy)[1]]
    for xi in (-1/np.sqrt(3), 1/np.sqrt(3)):
        for eta in (-1/np.sqrt(3), 1/np.sqrt(3)):
            n, dx, dy = shape_functions(xi, eta, hx, hy)
            bend = np.zeros((3, 12))
            bend[0, 1::3] = dx; bend[1, 2::3] = dy
            bend[2, 1::3] = dy; bend[2, 2::3] = dx
            assumed = np.array([.5*((1-eta)*ties[0]+(1+eta)*ties[1]),
                                .5*((1-xi)*ties[2]+(1+xi)*ties[3])])
            k += (bend.T@d@bend+assumed.T@ds@assumed)*(hx*hy/4)
            nn = np.outer(n, n)*(hx*hy/4)*o.density_kg_m3
            for component, inertia in ((0, h), (1, h**3/12), (2, h**3/12)):
                mass[component::3, component::3] += inertia*nn
    return k, mass


@dataclass
class PlateSystem:
    stiffness: object
    mass: object
    force: np.ndarray
    left: np.ndarray
    right: np.ndarray
    nodes: np.ndarray
    free: np.ndarray
    material_mask: np.ndarray
    hx: float
    hy: float
    options: CutPlateOptions


class CutPlateSolver:
    def __init__(self, options: CutPlateOptions): self.options = options

    def maximum_degrees_of_freedom(self): return 120000

    def grid_counts(self, spacing):
        return int(np.ceil(self.options.length_m/spacing)), int(np.ceil(self.options.width_m/spacing))

    def assemble(self, shape, kind, spacing, area):
        o = self.options; number(spacing, .0008, .02, 'Plate mesh spacing')
        nx, ny = self.grid_counts(spacing)
        require((nx+1)*(ny+1)*3 <= self.maximum_degrees_of_freedom(), 'Plate mesh exceeds DOF budget')
        hx = o.length_m/nx; hy = o.width_m/ny
        x = np.linspace(-o.length_m/2, o.length_m/2, nx+1)
        y = np.linspace(-o.width_m/2, o.width_m/2, ny+1)
        xx, yy = np.meshgrid(x, y, indexing='ij'); nodes = np.column_stack((xx.ravel(), yy.ravel()))
        cx, cy = np.meshgrid((x[:-1]+x[1:])/2, (y[:-1]+y[1:])/2, indexing='ij')
        holes = shape.contains(cx, cy, kind, area); mask = ~holes
        require(not (holes[0].any() or holes[-1].any() or holes[:, 0].any() or holes[:, -1].any()), 'Cut reaches outer rim')
        require(label(mask)[1] == 1, 'Disconnected material')
        require(kind == 'uncut' or label(holes)[1] == 2, 'Cut mesh lost opening connectivity')
        ix, iy = np.where(mask); first = ix*(ny+1)+iy
        elements = np.column_stack((first, first+ny+1, first+ny+2, first+1))
        dofs = (3*elements[:, :, None]+np.arange(3)).reshape(-1, 12)
        rows = np.repeat(dofs, 12, axis=1).ravel(); cols = np.tile(dofs, (1, 12)).ravel()
        ke, me = element_matrices(o, hx, hy); size = len(nodes)*3
        k = sparse.coo_matrix((np.tile(ke.ravel(), len(elements)), (rows, cols)), shape=(size, size)).tocsr()
        m = sparse.coo_matrix((np.tile(me.ravel(), len(elements)), (rows, cols)), shape=(size, size)).tocsr()
        active = np.unique(dofs)
        rim = (np.isclose(abs(nodes[:, 0]), o.length_m/2) | np.isclose(abs(nodes[:, 1]), o.width_m/2))
        constrained = 3*np.where(rim)[0]  # simply supported w=0; rotations free
        free = np.setdiff1d(active, constrained)
        def patch_load(center):
            load = np.zeros(size); total = 0.
            for corner, ex, ey in zip(elements, ix, iy):
                xa = max(x[ex], -o.patch_length_m/2); xb = min(x[ex+1], o.patch_length_m/2)
                ya = max(y[ey], center-o.patch_width_m/2); yb = min(y[ey+1], center+o.patch_width_m/2)
                if xa >= xb or ya >= yb: continue
                physical_area = (xb-xa)*(yb-ya); total += physical_area
                xi = 2*((xa+xb)/2-x[ex])/hx-1; eta = 2*((ya+yb)/2-y[ey])/hy-1
                n = shape_functions(xi, eta, hx, hy)[0]
                load[3*corner] += physical_area*n/(o.patch_length_m*o.patch_width_m)
            require(abs(total/(o.patch_length_m*o.patch_width_m)-1) < 1e-10, 'Bridge patch intersects cut or missing material')
            return load[free]
        left = patch_load(-o.foot_spacing_m/2); right = patch_load(o.foot_spacing_m/2)
        force = (left-right)*o.bridge_height_m/o.foot_spacing_m
        return PlateSystem(k[free][:, free].tocsc(), m[free][:, free].tocsc(), force, left, right, nodes, free, mask, hx, hy, o)

    def analyze(self, system, modes=64, complete_clusters=False):
        require(type(modes) is int and 4 <= modes <= 160, 'Bounded mode count required')
        k = system.stiffness; m = system.mass; f = system.force
        extra = 16 if complete_clusters else 4
        require(modes+extra < k.shape[0], 'Mode request exceeds plate degrees of freedom')
        factor = spla.splu(k)
        static = factor.solve(f); compliance = float(f@static)
        reciprocal_left = float(system.left@factor.solve(system.right))
        reciprocal_right = float(system.right@factor.solve(system.left))
        inverse = spla.LinearOperator(k.shape, matvec=factor.solve, dtype=float)
        values, vectors = spla.eigsh(k, k=modes+extra, M=m, sigma=0., OPinv=inverse, which='LM', v0=np.linspace(1, 2, k.shape[0]), tol=1e-9)
        order = np.argsort(values); values = values[order]; vectors = vectors[:, order]
        require(np.isfinite(values).all() and np.min(values) > 0 and compliance > 0, 'Invalid plate eigenproblem')
        requested_modes = modes
        if complete_clusters:
            while modes < len(values)-1 and np.sqrt(values[modes]/values[modes-1])-1 < .005:
                modes += 1
        cutoff_gap = float(np.sqrt(values[modes]/values[modes-1])-1)
        omitted_hz = (np.sqrt(values[modes:])/(2*np.pi)).tolist()
        values = values[:modes]; vectors = vectors[:, :modes]
        orthogonality = float(np.max(abs(vectors.T@(m@vectors)-np.eye(modes))))
        require(orthogonality < 1e-6, 'Invalid modal mass normalization')
        participation = vectors.T@f
        modal_compliance = float(np.sum(participation**2/values))
        residuals = np.linalg.norm(k@vectors-(m@vectors)*values, axis=0)/(np.linalg.norm(k@vectors, axis=0)+np.linalg.norm((m@vectors)*values, axis=0))
        require(float(residuals.max()) < 1e-6, 'Unconverged plate eigensolve')
        full_static = np.zeros(len(system.nodes)*3); full_static[system.free] = static
        frequencies = np.geomspace(30, 3000, 500)
        def mobility(count):
            s = 2j*np.pi*frequencies[:, None]; w = np.sqrt(values[:count])
            return np.sum(s*participation[None, :count]**2/(s*s+2*system.options.damping_ratio*w*s+w*w), axis=1)
        response = mobility(modes); half = mobility(modes//2)
        require(float(response.real.min()) >= -1e-12, 'Nonpassive driving-point mobility')
        return dict(dofs=k.shape[0], materialCells=int(system.material_mask.sum()),
            holeAreaM2=float((~system.material_mask).sum()*system.hx*system.hy), actualSpacingM=[system.hx, system.hy],
            staticRockingComplianceM_N=compliance, reciprocalRelativeError=abs(reciprocal_left-reciprocal_right)/max(abs(reciprocal_left), abs(reciprocal_right), 1e-30),
            staticRotationalComplianceRad_Nm=compliance/system.options.bridge_height_m**2,
            complianceDefinition='Generalized lateral bridge-tip displacement per lateral force, rigid lever; rotational compliance divides by bridge height squared',
            modalStaticFraction=modal_compliance/compliance, eigenResidual=float(residuals.max()),
            massOrthogonalityError=orthogonality, cutoffRelativeGap=cutoff_gap, nextOmittedHz=omitted_hz,
            requestedModes=requested_modes, retainedModes=modes,
            modesHz=(np.sqrt(values)/(2*np.pi)).tolist(), participation=participation.tolist(),
            frequenciesHz=frequencies.tolist(), mobilityReal=response.real.tolist(), mobilityImag=response.imag.tolist(),
            halfModeRelativeResponseError=float(np.linalg.norm(response-half)/np.linalg.norm(response)),
            minimumMobilityReal=float(response.real.min()), materialIdentity=identity(system.options)), full_static[0::3]


def analytic_frequencies(o, count=6):
    h = o.thickness_m; den = 1-o.poisson_xy**2*o.ey_pa/o.ex_pa
    d11 = o.ex_pa*h**3/(12*den); d22 = o.ey_pa*h**3/(12*den)
    d12 = o.poisson_xy*o.ey_pa*h**3/(12*den); d66 = o.gxy_pa*h**3/12
    values = []
    for i in range(1, 10):
        for j in range(1, 10):
            kx = i*np.pi/o.length_m; ky = j*np.pi/o.width_m
            values.append(np.sqrt((d11*kx**4+2*(d12+2*d66)*kx*kx*ky*ky+d22*ky**4)/(o.density_kg_m3*h))/(2*np.pi))
    return np.sort(values)[:count]
