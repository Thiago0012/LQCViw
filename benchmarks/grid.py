"""Write the synthetic cubic carbon scene used to benchmark increasing atom counts."""
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("atoms", type=int)
args = parser.parse_args()
if args.atoms <= 0:
    parser.error("atoms must be positive")
width = max(1, round(args.atoms ** (1 / 3)))
print(args.atoms)
print("synthetic Cartesian carbon grid; pitch 1.5 angstrom")
for i in range(args.atoms):
    print("C", 1.5 * (i % width), 1.5 * ((i // width) % width), 1.5 * (i // width**2))
