from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
EV_PER_EH=27.211386245988
KCAL_PER_EH=627.509474063
R_KCAL=0.00198720425864083
ELEMENTS='X H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og'.split()
@dataclass
class Calculation:
    source: str
    engine: str
    atomic_numbers: np.ndarray
    coords_angstrom: np.ndarray
    properties: dict=field(default_factory=dict)
    status: str='unknown'
    def __post_init__(self):
        self.atomic_numbers=np.asarray(self.atomic_numbers,dtype=int); self.coords_angstrom=np.asarray(self.coords_angstrom,dtype=float)
        if self.atomic_numbers.ndim!=1 or not len(self.atomic_numbers) or not np.all((self.atomic_numbers>=1)&(self.atomic_numbers<=118)): raise ValueError('invalid atoms')
        if self.coords_angstrom.ndim!=3 or self.coords_angstrom.shape[1:]!=(len(self.atomic_numbers),3) or not self.coords_angstrom.shape[0] or not np.isfinite(self.coords_angstrom).all(): raise ValueError('invalid coordinates')
def read_xyz(path):
    lines=Path(path).read_text(encoding='utf-8-sig').splitlines(); i=0; frames=[]; atomic=None
    while i<len(lines):
        if not lines[i].strip(): i+=1; continue
        n=int(lines[i]); i+=1
        if n<=0 or i+n>=len(lines): raise ValueError('incomplete XYZ frame')
        i+=1; numbers=[]; coords=[]
        for line in lines[i:i+n]:
            a,x,y,z,*_=line.split(); numbers.append(ELEMENTS.index(a.capitalize())); coords.append([float(x),float(y),float(z)])
        if atomic is None: atomic=numbers
        if numbers!=atomic: raise ValueError('atom order or composition changed')
        frames.append(coords); i+=n
    return Calculation(str(path),'XYZ',atomic or [],frames)
def read_cclib(path):
    from cclib.io import ccopen
    reader=ccopen(str(path))
    if reader is None: raise ValueError('unrecognized calculation')
    d=reader.parse(); props={}
    # cclib convention: scfenergies/moenergies in eV, freeenergy/enthalpy in Eh.
    for name,unit in {'scfenergies':'eV','moenergies':'eV','freeenergy':'Eh','enthalpy':'Eh','entropy':'Eh/K','temperature':'K','vibfreqs':'cm^-1','vibirs':'km/mol','charge':'1','mult':'1'}.items():
        if hasattr(d,name):
            v=getattr(d,name); props[name]={'value':np.asarray(v).tolist() if name!='moenergies' else [np.asarray(x).tolist() for x in v],'unit':unit,'origin':'cclib:'+name}
    meta=getattr(d,'metadata',{}); status='normal termination' if meta.get('success') is True else 'unknown or incomplete'
    return Calculation(str(path),str(meta.get('package',type(reader).__name__)),d.atomnos,d.atomcoords,props,status)
def load(path):
    return read_xyz(path) if Path(path).suffix.lower()=='.xyz' else read_cclib(path)
def distance(a,b): return float(np.linalg.norm(np.asarray(a)-np.asarray(b)))
def angle(a,b,c):
    u=np.asarray(a)-np.asarray(b); v=np.asarray(c)-np.asarray(b); norm=np.linalg.norm(u)*np.linalg.norm(v)
    if norm==0: raise ValueError('undefined angle')
    return float(np.degrees(np.arccos(np.clip(np.dot(u,v)/norm,-1,1))))
def relative_eh(values,reference=0):
    a=np.asarray(values,dtype=float); return (a-a[reference])*KCAL_PER_EH
def boltzmann(energies_kcal,temperature,degeneracy=None):
    e=np.asarray(energies_kcal,dtype=float); g=np.ones_like(e) if degeneracy is None else np.asarray(degeneracy,dtype=float)
    if e.ndim!=1 or e.size==0 or not np.isfinite(e).all() or not np.isfinite(temperature) or temperature<=0 or g.shape!=e.shape or not np.isfinite(g).all() or np.any(g<=0): raise ValueError('invalid Boltzmann input')
    logw=np.log(g)-(e-e.min())/(R_KCAL*temperature); w=np.exp(logw-logw.max()); return w/w.sum()
def gaussian_spectrum(grid,positions,intensities,fwhm):
    x=np.asarray(grid,dtype=float); p=np.asarray(positions,dtype=float); y=np.asarray(intensities,dtype=float)
    if p.ndim!=1 or p.shape!=y.shape or not np.isfinite(fwhm) or fwhm<=0: raise ValueError('invalid spectrum input')
    sigma=fwhm/(2*np.sqrt(2*np.log(2))); return np.sum(y[:,None]*np.exp(-0.5*((x[None,:]-p[:,None])/sigma)**2)/(sigma*np.sqrt(2*np.pi)),axis=0)
