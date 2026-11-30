"""Immutable molecular drafts. All coordinates are Cartesian Å, indices here start at zero."""

from dataclasses import dataclass, replace

import numpy as np

from ..model.records import Calculation


@dataclass(frozen=True)
class Draft:
    numbers: tuple
    positions: tuple
    bonds: tuple
    charges: tuple
    charge: int | None = None
    multiplicity: int | None = None

    @classmethod
    def from_frame(cls, calc, frame, pairs):
        if calc is None:
            return cls((), (), (), ())
        if any(calc.metadata.get("pbc", ())):
            raise ValueError(
                "O construtor molecular trabalha com coordenadas não periódicas."
            )
        # 0 marks a geometric/printed pair whose formal order is unknown.
        edges = []
        for row in pairs:
            a, b = sorted(map(int, row[:2]))
            order = float(row[2]) if len(row) == 3 else 0
            if (
                order == 4
                and calc.engine != "MDL V2000"
                and not calc.metadata.get("mdl_aromatic")
            ):
                order = 0
            edges.append((a, b, order))
        return cls(
            tuple(map(int, calc.atomic_numbers)),
            tuple(map(tuple, calc.coords_angstrom[frame])),
            tuple(edges),
            tuple(calc.metadata.get("formal_charges_e", [0] * len(calc.atom_ids))),
            calc.properties.get("charge", {}).get("value"),
            calc.properties.get("mult", {}).get("value"),
        )

    def with_atom(self, number, point, index=None, formal_charge=0):
        point = tuple(map(float, point))
        if len(point) != 3 or not np.isfinite(point).all() or not 1 <= number <= 118:
            raise ValueError("Informe um elemento e três coordenadas finitas.")
        if index is None:
            return replace(
                self,
                numbers=self.numbers + (number,),
                positions=self.positions + (point,),
                charges=self.charges + (formal_charge,),
                charge=None,
                multiplicity=None,
            )
        z, xyz, q = map(list, (self.numbers, self.positions, self.charges))
        z[index], xyz[index], q[index] = number, point, formal_charge
        return replace(
            self,
            numbers=tuple(z),
            positions=tuple(xyz),
            charges=tuple(q),
            charge=self.charge
            if number == self.numbers[index] and formal_charge == self.charges[index]
            else None,
            multiplicity=self.multiplicity
            if number == self.numbers[index] and formal_charge == self.charges[index]
            else None,
        )

    def without_atoms(self, removed):
        removed = set(removed)
        kept = [i for i in range(len(self.numbers)) if i not in removed]
        index = {old: new for new, old in enumerate(kept)}
        edges = tuple(
            (index[a], index[b], v)
            for a, b, v in self.bonds
            if a in index and b in index
        )
        return Draft(
            tuple(self.numbers[i] for i in kept),
            tuple(self.positions[i] for i in kept),
            edges,
            tuple(self.charges[i] for i in kept),
        )

    def with_bond(self, i, j, order):
        a, b = sorted((i, j))
        if a < 0 or b >= len(self.numbers) or a == b or order not in (None, 1, 2, 3, 4):
            raise ValueError("Selecione dois átomos distintos e uma ordem válida.")
        edges = [row for row in self.bonds if row[:2] != (a, b)]
        if order is not None:
            edges.append((a, b, order))
        return replace(self, bonds=tuple(sorted(edges)))

    def with_internal(self, indices, value):
        from ase import Atoms

        if len(set(indices)) != len(indices) or any(
            i < 0 or i >= len(self.numbers) for i in indices
        ):
            raise ValueError("Informe índices atômicos distintos e válidos.")
        atoms = Atoms(numbers=self.numbers, positions=self.positions)
        if len(indices) == 2 and value > 0:
            atoms.set_distance(*indices, value, fix=0)
        elif len(indices) == 3 and 0 < value < 180:
            atoms.set_angle(*indices, value)
        elif len(indices) == 4:
            atoms.set_dihedral(*indices, value)
        else:
            raise ValueError(
                "Use uma distância positiva, ângulo entre 0 e 180° ou diedro."
            )
        if not np.isfinite(atoms.positions).all():
            raise ValueError("A geometria selecionada é degenerada.")
        return replace(self, positions=tuple(map(tuple, atoms.positions)))

    def with_state(self, charge, multiplicity):
        electrons = sum(self.numbers) - charge
        if (
            electrons < 0
            or not 1 <= multiplicity <= electrons + 1
            or (electrons - multiplicity + 1) % 2
        ):
            raise ValueError(
                "Carga e multiplicidade incompatíveis com a contagem de elétrons."
            )
        return replace(self, charge=charge, multiplicity=multiplicity)

    def translated(self, indices, offset):
        delta = np.asarray(offset, dtype=float)
        selected = set(indices)
        if not selected or not selected <= set(range(len(self.positions))) or delta.shape != (3,) or not np.isfinite(delta).all():
            raise ValueError("Seleção ou deslocamento cartesiano inválido.")
        positions = tuple(tuple(np.asarray(pt) + delta) if i in selected else pt
                          for i, pt in enumerate(self.positions))
        return replace(self, positions=positions)

    def reflected(self, indices, plane):
        """Mirror selected Cartesian sites across the oriented plane through three anchors."""
        xyz = np.array(self.positions, dtype=float)
        selected = np.asarray(indices, dtype=int)
        anchors = np.asarray(plane, dtype=float)
        if (selected.ndim != 1 or selected.size == 0 or np.any(selected < 0)
                or np.any(selected >= len(xyz)) or anchors.shape != (3, 3)
                or not np.isfinite(anchors).all()):
            raise ValueError("Selecione os átomos e defina um plano de três pontos.")
        u, v = anchors[1:] - anchors[0]
        normal = np.cross(u, v)
        norm = np.linalg.norm(normal)
        if norm <= 1e-10 * max(1., np.linalg.norm(u) * np.linalg.norm(v)):
            raise ValueError("Os três pontos do plano devem ser distintos e não colineares.")
        normal /= norm
        xyz[selected] -= 2 * np.outer((xyz[selected] - anchors[0]) @ normal, normal)
        return replace(self, positions=tuple(map(tuple, xyz)))

    def connected_fragment(self, atom):
        adjacent = [[] for _ in self.numbers]
        for a, b, _ in self.bonds:
            adjacent[a].append(b)
            adjacent[b].append(a)
        seen = {atom}
        todo = [atom]
        while todo:
            neighbors = set(adjacent[todo.pop()]) - seen
            seen.update(neighbors)
            todo.extend(neighbors)
        return sorted(seen)

    def with_fragment(self, smiles, center=None):
        from rdkit import Chem
        from rdkit.Chem import AllChem

        mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
        if AllChem.EmbedMolecule(mol, randomSeed=87) != 0:
            raise ValueError("Falha na geração das coordenadas do fragmento.")
        pts = mol.GetConformer().GetPositions()
        if center is not None:
            pts += np.asarray(center) - pts.mean(axis=0)
        elif self.positions:
            pts[:, 0] += np.max(np.array(self.positions)[:, 0]) - pts[:, 0].min() + 3.0
        offset = len(self.numbers)
        bonds = tuple(
            (
                offset + min(b.GetBeginAtomIdx(), b.GetEndAtomIdx()),
                offset + max(b.GetBeginAtomIdx(), b.GetEndAtomIdx()),
                4 if b.GetIsAromatic() else int(b.GetBondTypeAsDouble()),
            )
            for b in mol.GetBonds()
        )
        return Draft(
            self.numbers + tuple(a.GetAtomicNum() for a in mol.GetAtoms()),
            self.positions + tuple(map(tuple, pts)),
            self.bonds + bonds,
            self.charges + tuple(a.GetFormalCharge() for a in mol.GetAtoms()),
        )

    def organic_geometry(self, optimize=False):
        from rdkit import Chem
        from rdkit.Chem import AllChem

        if (
            not self.numbers
            or len(self.numbers) > 128
            or not set(self.numbers) <= {1, 6, 7, 8, 9, 15, 16, 17, 35, 53}
        ):
            raise ValueError(
                "A ferramenta RDKit admite estruturas orgânicas até 128 átomos."
            )
        if self.multiplicity not in (None, 1) or (
            self.charge is not None and self.charge != sum(self.charges)
        ):
            raise ValueError(
                "Confira as cargas formais e a camada fechada para este modelo RDKit."
            )
        mol = Chem.RWMol()
        for z, q in zip(self.numbers, self.charges):
            atom = Chem.Atom(z)
            atom.SetFormalCharge(q)
            mol.AddAtom(atom)
        conf = Chem.Conformer(len(self.numbers))
        for i, pt in enumerate(self.positions):
            conf.SetAtomPosition(i, pt)
        mol.AddConformer(conf)
        types = {
            1: Chem.BondType.SINGLE,
            2: Chem.BondType.DOUBLE,
            3: Chem.BondType.TRIPLE,
            4: Chem.BondType.AROMATIC,
        }
        for a, b, v in self.bonds:
            if v not in types:
                raise ValueError(
                    "Atribua as ordens formais antes de usar esta ferramenta."
                )
            mol.AddBond(a, b, types[v])
        Chem.SanitizeMol(mol)
        if any(a.GetNumRadicalElectrons() for a in mol.GetAtoms()):
            raise ValueError("Estrutura radicalar fora da cobertura desta ferramenta.")
        if optimize:
            if any(a.GetNumImplicitHs() for a in mol.GetAtoms()):
                raise ValueError(
                    "Adicione os hidrogênios explícitos antes de otimizar."
                )
            if not AllChem.MMFFHasAllMoleculeParams(mol):
                raise ValueError("Parâmetros MMFF94 indisponíveis para a estrutura.")
            if AllChem.MMFFOptimizeMolecule(mol, maxIters=500) != 0:
                raise ValueError("A otimização MMFF94 não convergiu em 500 iterações.")
        else:
            mol = Chem.AddHs(mol, addCoords=True)
        return Draft(
            tuple(a.GetAtomicNum() for a in mol.GetAtoms()),
            tuple(map(tuple, mol.GetConformer().GetPositions())),
            tuple(
                (
                    min(b.GetBeginAtomIdx(), b.GetEndAtomIdx()),
                    max(b.GetBeginAtomIdx(), b.GetEndAtomIdx()),
                    4 if b.GetIsAromatic() else int(b.GetBondTypeAsDouble()),
                )
                for b in mol.GetBonds()
            ),
            tuple(a.GetFormalCharge() for a in mol.GetAtoms()),
            self.charge,
            self.multiplicity,
        )

    def record(self, parent=None, frame=0):
        if not self.numbers:
            raise ValueError("Insira pelo menos um átomo.")
        meta = {
            "edited": True,
            "formal_charges_e": list(self.charges),
            "mdl_aromatic": True,
            "bond_origin": "Topologia de trabalho do editor · pares sem ordem formal permanecem indeterminados",
        }
        if parent is not None:
            meta.update(parent=parent.id, parent_frame=frame)
        props = {}
        for key, val, unit in (
            ("charge", self.charge, "e"),
            ("mult", self.multiplicity, "1"),
        ):
            if val is not None:
                props[key] = {
                    "value": val,
                    "unit": unit,
                    "origin": "estado eletrônico definido para a estrutura",
                }
        edges = tuple((a, b, v) if v else (a, b) for a, b, v in self.bonds)
        return Calculation(
            parent.source if parent else "Estrutura construída",
            "Geometria editada",
            self.numbers,
            [self.positions],
            props,
            metadata=meta,
            bonds=edges,
        )
