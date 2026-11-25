import argparse,json
from .core import load
p=argparse.ArgumentParser(description='LQCViw experimental CLI'); p.add_argument('path'); a=p.parse_args(); c=load(a.path)
print(json.dumps(dict(source=c.source,engine=c.engine,atoms=len(c.atomic_numbers),frames=len(c.coords_angstrom),status=c.status,properties=c.properties),ensure_ascii=False,indent=2))
